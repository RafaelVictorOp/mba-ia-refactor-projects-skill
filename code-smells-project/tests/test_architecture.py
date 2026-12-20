import sqlite3
from unittest.mock import patch

from database import get_db, limpar_banco
from schema import criar_schema
from seed import carregar_demo
from services.reports import calcular_desconto
from tests.support import ApiTestCase, app, SENHAS_DEMO


class ArchitectureTests(ApiTestCase):
    def test_opening_connection_and_creating_schema_do_not_seed(self):
        with patch.dict(app.config, DATABASE=":memory:"), app.app_context():
            db = get_db()
            self.assertIsNone(db.execute("SELECT name FROM sqlite_master").fetchone())
            criar_schema(db)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM produtos").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0], 0)

    def test_seed_preserves_existing_users_with_empty_catalog(self):
        with app.app_context():
            db = get_db()
            with db:
                db.execute("DELETE FROM produtos")
                db.execute("UPDATE usuarios SET nome = 'Personalizado' WHERE id = 1")
            carregar_demo(db, SENHAS_DEMO)
            carregar_demo(db, SENHAS_DEMO)
            self.assertEqual(db.execute("SELECT nome FROM usuarios WHERE id = 1").fetchone()[0], "Personalizado")
        self.assertEqual(self.database_counts(), dict(produtos=10, usuarios=3, pedidos=0, itens=0))

    def test_reset_rolls_back_on_partial_failure(self):
        with app.app_context():
            db = get_db()
            db.execute("""CREATE TRIGGER impedir_limpeza BEFORE DELETE ON usuarios
                          BEGIN SELECT RAISE(ABORT, 'teste'); END""")
            with self.assertRaises(sqlite3.IntegrityError):
                limpar_banco()
        self.assertEqual(self.database_counts()["produtos"], 10)

    def test_create_and_update_apply_same_catalog_rules(self):
        self.login_admin()
        original = self.client.get("/produtos/1").get_json()
        for change in ({"nome": "A"}, {"nome": "X" * 201}, {"categoria": "inexistente"}):
            with self.subTest(change=change):
                data = {"nome": "Produto", "preco": 10, "estoque": 1, **change}
                post = self.client.post("/produtos", json=data)
                put = self.client.put("/produtos/1", json=data)
                self.assertEqual((post.status_code, put.status_code), (400, 400))
                self.assertEqual(post.get_json(), put.get_json())
        self.assertEqual(self.client.get("/produtos/1").get_json(), original)

    def test_discount_thresholds(self):
        for revenue, expected in ((1000, 0), (5000, 100), (10000, 500), (11000, 1100)):
            self.assertEqual(calcular_desconto(revenue), expected)
