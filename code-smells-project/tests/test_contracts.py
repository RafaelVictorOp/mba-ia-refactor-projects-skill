from unittest.mock import patch

from tests.support import ApiTestCase, app


class PublicContractTests(ApiTestCase):
    def test_internal_error_keeps_diagnostics_out_of_http_and_logs(self):
        detail = "dado interno simulado"
        with patch("controllers.catalog.products.get_todos_produtos", side_effect=RuntimeError(detail)):
            with self.assertLogs(app.logger, level="ERROR") as logs:
                response = self.client.get("/produtos")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json(), {"erro": "Erro interno do servidor"})
        self.assertIn("RuntimeError", logs.output[0])
        self.assertIn("listar_produtos", logs.output[0])
        self.assertNotIn(detail, logs.output[0])

    def test_routing_error_preserves_status_and_allow_header(self):
        missing = self.client.get("/rota-inexistente")
        self.assertEqual(missing.status_code, 404)
        self.assertTrue(missing.is_json)
        invalid_method = self.client.post("/health")
        self.assertEqual(invalid_method.status_code, 405)
        self.assertIn("GET", invalid_method.headers["Allow"])

    def test_invalid_price_filter_returns_400(self):
        response = self.client.get("/produtos/busca?preco_min=invalido")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json(), {"erro": "Filtro de preço inválido"})

    def test_product_name_with_apostrophe_is_persisted_and_searchable(self):
        self.login_admin()
        name = "Copo d'água"
        created = self.client.post("/produtos", json={"nome": name, "preco": 10, "estoque": 2})
        self.assertEqual(created.status_code, 201)
        product_id = created.get_json()["dados"]["id"]

        found = self.client.get("/produtos/busca", query_string={"q": "d'água"})
        self.assertEqual(found.status_code, 200)
        self.assertEqual(
            [(product["id"], product["nome"]) for product in found.get_json()["dados"]],
            [(product_id, name)],
        )

    def test_root_describes_the_public_api(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["mensagem"], "Bem-vindo à API da Loja")
        self.assertEqual(payload["versao"], "1.0.0")
        self.assertEqual(payload["endpoints"]["produtos"], "/produtos")
        self.assertEqual(payload["endpoints"]["pedidos"], "/pedidos")

    def test_seeded_products_keep_their_response_shape(self):
        response = self.client.get("/produtos")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["sucesso"])
        self.assertEqual(len(payload["dados"]), 10)
        self.assertEqual(
            set(payload["dados"][0]),
            {"id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em"},
        )

    def test_product_search_preserves_filters_and_envelope(self):
        response = self.client.get(
            "/produtos/busca",
            query_string={"q": "Mouse", "categoria": "informatica", "preco_max": "100"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertTrue(payload["sucesso"])
        self.assertEqual(payload["dados"][0]["nome"], "Mouse Wireless")

    def test_product_creation_persists_and_returns_identifier(self):
        self.login_admin()
        response = self.client.post(
            "/produtos",
            json={
                "nome": "Livro de Python",
                "descricao": "Guia pratico",
                "preco": 79.9,
                "estoque": 4,
                "categoria": "livros",
            },
        )

        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertTrue(payload["sucesso"])
        product = self.client.get(f"/produtos/{payload['dados']['id']}")
        self.assertEqual(product.status_code, 200)
        self.assertEqual(product.get_json()["dados"]["nome"], "Livro de Python")

    def test_valid_login_preserves_public_user_payload(self):
        response = self.login()

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["sucesso"])
        self.assertEqual(payload["mensagem"], "Login OK")
        self.assertEqual(payload["dados"]["email"], "joao@email.com")
        self.assertEqual(payload["dados"]["tipo"], "cliente")
        self.assertNotIn("senha", payload["dados"])

    def test_invalid_login_keeps_401_contract(self):
        response = self.client.post(
            "/login", json={"email": "joao@email.com", "senha": "incorreta"}
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.get_json(),
            {"erro": "Email ou senha inválidos", "sucesso": False},
        )

    def test_health_keeps_only_the_characterized_public_fields(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["database"], "connected")
        self.assertEqual(payload["versao"], "1.0.0")
