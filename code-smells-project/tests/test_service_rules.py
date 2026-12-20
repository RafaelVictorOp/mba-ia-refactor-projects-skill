from unittest import TestCase
from unittest.mock import patch

from errors import EntradaInvalida
from services import orders, users


class ServiceRuleTests(TestCase):
    def test_order_for_another_user_is_rejected_before_persistence(self):
        ator = {"id": 2, "tipo": "cliente"}
        dados = {"usuario_id": 3, "itens": [{"produto_id": 1, "quantidade": 1}]}
        with patch("services.orders.criar_pedido") as persistir:
            with self.assertRaises(orders.PedidoNaoAutorizado):
                orders.criar_pedido_para(dados, ator)
        persistir.assert_not_called()

    def test_invalid_credentials_are_rejected_before_repository_access(self):
        dados = {"email": "pessoa@example.invalid", "senha": None}
        with patch("services.users.users.login_usuario") as login:
            with self.assertRaisesRegex(EntradaInvalida, "Email e senha são obrigatórios"):
                users.autenticar_usuario(dados)
        login.assert_not_called()
