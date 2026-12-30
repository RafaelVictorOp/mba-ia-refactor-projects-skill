from flask import Blueprint

from auth import exige_acesso
from controllers import catalog, identity, orders, reports, system, users

api = Blueprint("api", __name__)

api.add_url_rule("/", "index", system.index)
api.add_url_rule("/produtos", "listar_produtos", catalog.listar_produtos, methods=["GET"])
api.add_url_rule("/produtos/busca", "buscar_produtos", catalog.buscar_produtos, methods=["GET"])
api.add_url_rule("/produtos/<int:id>", "buscar_produto", catalog.buscar_produto, methods=["GET"])
api.add_url_rule("/produtos", "criar_produto", exige_acesso(admin=True)(catalog.criar_produto), methods=["POST"])
api.add_url_rule("/produtos/<int:id>", "atualizar_produto", exige_acesso(admin=True)(catalog.atualizar_produto), methods=["PUT"])
api.add_url_rule("/produtos/<int:id>", "deletar_produto", exige_acesso(admin=True)(catalog.deletar_produto), methods=["DELETE"])

api.add_url_rule("/usuarios", "listar_usuarios", exige_acesso(admin=True)(users.listar_usuarios), methods=["GET"])
api.add_url_rule("/usuarios/<int:id>", "buscar_usuario", exige_acesso(titular="id")(users.buscar_usuario), methods=["GET"])
api.add_url_rule("/usuarios", "criar_usuario", users.criar_usuario, methods=["POST"])
api.add_url_rule("/login", "login", identity.login, methods=["POST"])

api.add_url_rule("/pedidos", "criar_pedido", exige_acesso()(orders.criar_pedido), methods=["POST"])
api.add_url_rule("/pedidos", "listar_todos_pedidos", exige_acesso(admin=True)(orders.listar_todos_pedidos), methods=["GET"])
api.add_url_rule("/pedidos/usuario/<int:usuario_id>", "listar_pedidos_usuario",
                 exige_acesso(titular="usuario_id")(orders.listar_pedidos_usuario), methods=["GET"])
api.add_url_rule("/pedidos/<int:pedido_id>/status", "atualizar_status_pedido",
                 exige_acesso(admin=True)(orders.atualizar_status_pedido), methods=["PUT"])

api.add_url_rule("/relatorios/vendas", "relatorio_vendas", exige_acesso(admin=True)(reports.relatorio_vendas), methods=["GET"])

api.add_url_rule("/health", "health_check", system.health_check, methods=["GET"])

api.add_url_rule(
    "/admin/reset-db", "reset_database", exige_acesso(admin=True)(system.reset_database), methods=["POST"],
)
api.add_url_rule(
    "/admin/query", "executar_query", exige_acesso(admin=True)(system.executar_query), methods=["POST"],
)
