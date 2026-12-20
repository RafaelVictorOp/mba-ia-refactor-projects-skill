import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from database import get_db
from repositories import orders
from services.orders import criar_pedido
from tests.support import ApiTestCase, app


class OrderContractTests(ApiTestCase):
    def test_status_validation_preserves_order_until_valid_update(self):
        self.login_admin()
        created = self.client.post(
            "/pedidos",
            json={"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 1}]},
        )
        self.assertEqual(created.status_code, 201)
        pedido_id = created.json["dados"]["pedido_id"]
        rota = f"/pedidos/{pedido_id}/status"

        invalid = self.client.put(rota, json={"status": "inexistente"})
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.json, {"erro": "Status inválido"})
        self.assertEqual(self.client.get("/pedidos").json["dados"][0]["status"], "pendente")

        with patch("services.orders.notificar_status_pedido") as notify:
            self.assertEqual(self.client.put(rota, json={"status": "aprovado"}).status_code, 200)
            notify.assert_called_once_with(pedido_id, "aprovado")
        self.assertEqual(self.client.get("/pedidos").json["dados"][0]["status"], "aprovado")

    def test_order_notification_is_dispatched_after_successful_write(self):
        self.login()
        with patch("services.orders.notificar_pedido_criado") as notify:
            response = self.client.post(
                "/pedidos",
                json={"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 1}]},
            )
        self.assertEqual(response.status_code, 201)
        notify.assert_called_once_with(response.json["dados"]["pedido_id"])
        self.assertEqual(self.database_counts()["itens"], 1)

    def test_order_listings_use_one_query_and_preserve_item_order(self):
        with app.app_context():
            first = criar_pedido(2, [{"produto_id": 2, "quantidade": 1}, {"produto_id": 1, "quantidade": 1}])
            second = criar_pedido(3, [{"produto_id": 2, "quantidade": 1}])
            db = get_db()
            db.execute("DELETE FROM produtos WHERE id = 1")
            db.commit()
            queries = []
            db.set_trace_callback(queries.append)
            try:
                all_orders = orders.get_todos_pedidos()
                self.assertEqual(len(queries), 1)
                queries.clear()
                user_orders = orders.get_pedidos_usuario(2)
                self.assertEqual(len(queries), 1)
            finally:
                db.set_trace_callback(None)
        self.assertEqual([order["id"] for order in all_orders], [first["pedido_id"], second["pedido_id"]])
        self.assertEqual(user_orders, all_orders[:1])
        self.assertEqual(
            [(item["produto_id"], item["produto_nome"]) for item in user_orders[0]["itens"]],
            [(2, "Mouse Wireless"), (1, "Desconhecido")],
        )

    def test_invalid_items_do_not_change_database(self):
        self.login()
        before = self.database_counts()
        stock = self.client.get("/produtos/2").json["dados"]["estoque"]
        for itens in (None, {}, [None], [{}], [{"produto_id": "2", "quantidade": 1}],
                      [{"produto_id": 2, "quantidade": True}], [{"produto_id": 2, "quantidade": -1}]):
            with self.subTest(itens=itens):
                response = self.client.post("/pedidos", json={"usuario_id": 2, "itens": itens})
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.database_counts(), before)
        self.assertEqual(self.client.get("/produtos/2").json["dados"]["estoque"], stock)

    def test_order_rolls_back_if_second_item_cannot_be_written(self):
        before = self.database_counts()
        with app.app_context():
            db = get_db()
            db.execute("""
                CREATE TRIGGER falhar_segundo_item BEFORE INSERT ON itens_pedido
                WHEN NEW.produto_id = 2
                BEGIN SELECT RAISE(ABORT, 'falha simulada'); END
            """)
            db.commit()
            with self.assertRaises(sqlite3.IntegrityError):
                criar_pedido(2, [{"produto_id": 1, "quantidade": 1}, {"produto_id": 2, "quantidade": 1}])
            self.assertEqual(db.execute("SELECT estoque FROM produtos WHERE id = 1").fetchone()[0], 10)
        self.assertEqual(self.database_counts(), before)

    def test_order_concurrency_only_one_order_can_take_last_unit(self):
        with app.app_context():
            db = get_db()
            db.execute("UPDATE produtos SET estoque = 1 WHERE id = 2")
            db.commit()
        barrier = Barrier(2)

        def comprar():
            with app.app_context():
                barrier.wait(timeout=5)
                return criar_pedido(2, [{"produto_id": 2, "quantidade": 1}])

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: comprar(), range(2)))
        self.assertEqual(sum("pedido_id" in result for result in results), 1)
        self.assertIn({"erro": "Estoque insuficiente para Mouse Wireless"}, results)
        self.assertEqual(self.database_counts()["itens"], 1)
        with app.app_context():
            self.assertEqual(get_db().execute("SELECT estoque FROM produtos WHERE id = 2").fetchone()[0], 0)

    def test_create_order_is_atomic_from_the_http_contract_perspective(self):
        self.login()
        before = self.client.get("/produtos/2").get_json()["dados"]["estoque"]

        response = self.client.post(
            "/pedidos",
            json={"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 2}]},
        )

        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertTrue(payload["sucesso"])
        self.assertEqual(payload["dados"]["total"], 179.8)
        self.assertIn("pedido_id", payload["dados"])
        after = self.client.get("/produtos/2").get_json()["dados"]["estoque"]
        self.assertEqual(after, before - 2)
        self.assertEqual(self.database_counts()["itens"], 1)

    def test_user_order_listing_preserves_nested_item_shape(self):
        self.login()
        created = self.client.post(
            "/pedidos",
            json={"usuario_id": 2, "itens": [{"produto_id": 2, "quantidade": 1}]},
        )
        self.assertEqual(created.status_code, 201)

        response = self.client.get("/pedidos/usuario/2")

        self.assertEqual(response.status_code, 200)
        order = response.get_json()["dados"][0]
        self.assertEqual(
            set(order),
            {"id", "usuario_id", "status", "total", "criado_em", "itens"},
        )
        self.assertEqual(order["itens"][0]["produto_nome"], "Mouse Wireless")

    def test_empty_order_is_rejected_without_writes(self):
        self.login()
        before = self.database_counts()

        response = self.client.post("/pedidos", json={"usuario_id": 2, "itens": []})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["erro"], "Pedido deve ter pelo menos 1 item")
        self.assertEqual(self.database_counts(), before)

    def test_sales_report_preserves_discount_rule(self):
        self.login_admin()
        self.client.post(
            "/pedidos",
            json={"usuario_id": 2, "itens": [{"produto_id": 1, "quantidade": 1}]},
        )

        response = self.client.get("/relatorios/vendas")

        self.assertEqual(response.status_code, 200)
        report = response.get_json()["dados"]
        self.assertEqual(report["total_pedidos"], 1)
        self.assertEqual(report["faturamento_bruto"], 5999.99)
        self.assertEqual(report["desconto_aplicavel"], 300.0)
        self.assertEqual(report["faturamento_liquido"], 5699.99)
