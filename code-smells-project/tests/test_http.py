"""Exercita os 19 pares método/caminho originais em HTTP com SQLite descartável."""
import json
import secrets
from http.cookiejar import CookieJar
from threading import Thread
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

from werkzeug.serving import make_server

from tests.support import ApiTestCase, SENHAS_DEMO, app


class HttpContractTests(ApiTestCase):
    def test_original_routes(self):
        with make_server("127.0.0.1", 0, app) as server:
            thread = Thread(target=server.serve_forever)
            thread.start()
            try:
                self.exercise_api(f"http://127.0.0.1:{server.server_port}")
            finally:
                server.shutdown()
                thread.join()

    def exercise_api(self, base):
        client = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

        def call(method, path, data=None, status=200):
            body = json.dumps(data).encode() if data is not None else None
            req = Request(base + path, body, {"Content-Type": "application/json"}, method=method)
            with client.open(req, timeout=5) as response:
                self.assertEqual(response.status, status, path)
                payload = json.load(response)
                self.assertIsInstance(payload, dict)
                return payload

        self.assertIn("endpoints", call("GET", "/"))
        self.assertEqual(call("GET", "/health")["status"], "ok")
        self.assertEqual(len(call("GET", "/produtos")["dados"]), 10)
        self.assertEqual(call("GET", "/produtos/busca?q=Mouse")["total"], 1)
        call("POST", "/usuarios", {"nome": "Ana", "email": "ana@example.org",
                                   "senha": secrets.token_urlsafe()}, 201)
        call("POST", "/login", {"email": "admin@loja.com", "senha": SENHAS_DEMO["DEMO_ADMIN_PASSWORD"]})
        self.assertEqual(len(call("GET", "/usuarios")["dados"]), 4)
        self.assertEqual(call("GET", "/usuarios/2")["dados"]["id"], 2)
        product = {"nome": "Livro", "preco": 10, "estoque": 2}
        item = call("POST", "/produtos", product, 201)["dados"]["id"]
        path = f"/produtos/{item}"
        call("PUT", path, {**product, "nome": "Livro novo"})
        self.assertEqual(call("GET", path)["dados"]["nome"], "Livro novo")
        call("DELETE", path)
        order = {"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 1}]}
        number = call("POST", "/pedidos", order, 201)["dados"]["pedido_id"]
        call("PUT", f"/pedidos/{number}/status", {"status": "aprovado"})
        for path in ("/pedidos", "/pedidos/usuario/2"):
            self.assertEqual(call("GET", path)["dados"][0]["status"], "aprovado")
        call("GET", "/relatorios/vendas")
        call("POST", "/admin/query", {"sql": "SELECT COUNT(*) FROM produtos"})
        call("POST", "/admin/reset-db")
        self.assertFalse(any(self.database_counts().values()))
