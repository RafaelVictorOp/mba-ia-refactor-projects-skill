import secrets
from unittest.mock import patch

from werkzeug.security import check_password_hash

from database import get_db
from schema import criar_schema
from seed import carregar_demo
from tests.support import ApiTestCase, app, SENHAS_DEMO


class SecurityContractTests(ApiTestCase):

    def test_admin_query_only_accepts_fixed_catalog_count(self):
        rota = "/admin/query"
        consulta = {"sql": "SELECT COUNT(*) FROM produtos"}
        self.assertEqual(self.client.post(rota, json=consulta).status_code, 401)
        self.login()
        self.assertEqual(self.client.post(rota, json=consulta).status_code, 403)
        self.login_admin()
        antes = self.database_counts()
        for dados in ({}, [], {"sql": 1}, {"sql": "SELECT * FROM usuarios"},
                      {"sql": "DELETE FROM produtos"}, {"sql": "SELECT COUNT(*) FROM produtos; SELECT 1"}):
            with self.subTest(dados=dados):
                self.assertEqual(self.client.post(rota, json=dados).status_code, 400)
        resposta = self.client.post(rota, json=consulta)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json, {"dados": [{"COUNT(*)": 10}], "sucesso": True})
        self.assertEqual(self.database_counts(), antes)

    def test_health_does_not_expose_internal_or_secret_values(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {"status": "ok", "database": "connected", "versao": "1.0.0"},
        )

    def test_health_failure_hides_internal_details(self):
        with patch("controllers.system.banco_disponivel", return_value=False):
            with self.assertLogs(app.logger, level="WARNING"):
                response = self.client.get("/health")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json(), {"status": "erro"})

    def test_user_listing_never_returns_passwords(self):
        self.login_admin()
        response = self.client.get("/usuarios")

        self.assertEqual(response.status_code, 200)
        users = response.get_json()["dados"]
        self.assertTrue(users)
        for user in users:
            self.assertEqual(set(user), {"id", "nome", "email", "tipo", "criado_em"})
            detail = self.client.get(f"/usuarios/{user['id']}")
            self.assertEqual(detail.status_code, 200)
            self.assertEqual(set(detail.get_json()["dados"]), set(user))

    def test_protected_routes_require_session(self):
        antes = self.database_counts()
        rotas = (
            ("POST", "/produtos"), ("PUT", "/produtos/1"), ("DELETE", "/produtos/1"),
            ("GET", "/usuarios"), ("GET", "/usuarios/2"), ("POST", "/pedidos"),
            ("GET", "/pedidos"), ("GET", "/pedidos/usuario/2"),
            ("PUT", "/pedidos/1/status"), ("GET", "/relatorios/vendas"),
            ("POST", "/admin/reset-db"),
        )
        for metodo, rota in rotas:
            with self.subTest(metodo=metodo, rota=rota):
                self.assertEqual(self.client.open(rota, method=metodo).status_code, 401)
        self.assertEqual(self.database_counts(), antes)

    def test_customer_can_read_only_own_data_and_cannot_use_admin_routes(self):
        login = self.login()
        self.assertIn("HttpOnly", login.headers["Set-Cookie"])
        self.assertIn("SameSite=Lax", login.headers["Set-Cookie"])
        antes = self.database_counts()
        self.assertEqual(self.client.get("/usuarios/2").status_code, 200)
        self.assertEqual(self.client.get("/pedidos/usuario/2").status_code, 200)

        rotas = (
            ("POST", "/produtos"), ("PUT", "/produtos/1"), ("DELETE", "/produtos/1"),
            ("GET", "/usuarios"), ("GET", "/usuarios/3"), ("GET", "/pedidos"),
            ("GET", "/pedidos/usuario/3"), ("PUT", "/pedidos/1/status"),
            ("GET", "/relatorios/vendas"), ("POST", "/admin/reset-db"),
        )
        for metodo, rota in rotas:
            with self.subTest(metodo=metodo, rota=rota):
                self.assertEqual(self.client.open(rota, method=metodo).status_code, 403)

        pedido = {"usuario_id": 3, "itens": [{"produto_id": 1, "quantidade": 1}]}
        self.assertEqual(self.client.post("/pedidos", json=pedido).status_code, 403)
        self.assertEqual(self.database_counts(), antes)

    def test_admin_reset_checks_origin_and_invalidates_deleted_users_session(self):
        self.login_admin()
        antes = self.database_counts()
        bloqueado = self.client.post("/admin/reset-db", headers={"Origin": "http://other.localhost"})
        self.assertEqual(bloqueado.status_code, 403)
        self.assertEqual(self.database_counts(), antes)

        response = self.client.post("/admin/reset-db", headers={"Origin": "http://localhost"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"mensagem": "Banco de dados resetado", "sucesso": True})
        self.assertEqual(self.database_counts(), dict(produtos=0, usuarios=0, pedidos=0, itens=0))
        self.assertEqual(self.client.get("/usuarios").status_code, 401)

    def test_failed_login_clears_previous_session(self):
        self.login_admin()
        response = self.client.post("/login", json={"email": "admin@loja.com", "senha": "inválida"})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.client.get("/usuarios").status_code, 401)

    def test_signup_and_seed_store_only_hashes_and_signup_cannot_choose_role(self):
        email = "novo@example.test"
        senha = secrets.token_urlsafe(24)
        response = self.client.post(
            "/usuarios", json={"nome": "Novo Usuário", "email": email, "senha": senha, "tipo": "admin"}
        )
        self.assertEqual(response.status_code, 201)
        with app.app_context():
            db = get_db()
            novo = db.execute("SELECT senha, senha_hash, tipo FROM usuarios WHERE email = ?", (email,)).fetchone()
            demo = db.execute("SELECT senha, senha_hash FROM usuarios WHERE id = 1").fetchone()
        self.assertIsNone(novo["senha"])
        self.assertEqual(novo["tipo"], "cliente")
        self.assertTrue(check_password_hash(novo["senha_hash"], senha))
        self.assertIsNone(demo["senha"])
        self.assertTrue(check_password_hash(demo["senha_hash"], SENHAS_DEMO["DEMO_ADMIN_PASSWORD"]))

    def test_existing_database_migrates_on_valid_login_and_rotates_demo_credentials(self):
        with patch.dict(app.config, DATABASE=f"{self.temp_dir.name}/legacy.db"):
            self.check_legacy_database()

    def check_legacy_database(self):
        senha = secrets.token_urlsafe(24)
        email = "legado@example.test"
        with app.app_context():
            db = get_db()
            with db:
                db.execute("""
                    CREATE TABLE usuarios (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        nome TEXT, email TEXT, senha TEXT, tipo TEXT, criado_em TIMESTAMP
                    )
                """)
                db.executemany(
                    "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                    (("Pessoa", email, senha, "cliente"), ("Admin", "admin@loja.com", senha, "admin")),
                )
            criar_schema(db)
            criar_schema(db)

        for conta, informada in (("admin@loja.com", senha), (email, "inválida")):
            self.assertEqual(self.client.post("/login", json={"email": conta, "senha": informada}).status_code, 401)
        with app.app_context():
            self.assertEqual(get_db().execute("SELECT senha FROM usuarios WHERE id = 1").fetchone()[0], senha)

        for _ in range(2):
            response = self.client.post("/login", json={"email": email, "senha": senha})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()["dados"]["id"], 1)

        with app.app_context():
            db = get_db()
            migrado = db.execute("SELECT senha, senha_hash FROM usuarios WHERE id = 1").fetchone()
            self.assertIsNone(migrado["senha"])
            self.assertTrue(check_password_hash(migrado["senha_hash"], senha))
            carregar_demo(db, SENHAS_DEMO)

        self.assertEqual(self.login_admin().get_json()["dados"]["id"], 2)
