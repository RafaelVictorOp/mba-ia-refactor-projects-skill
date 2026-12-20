import logging

from flask import Flask, jsonify
from flask_cors import CORS
from controllers import catalog, identity, orders, reports, system, users
from auth import exige_acesso
from config import load_config
from database import close_db, get_db
from errors import configurar_erros
from schema import criar_schema

app = Flask(__name__)
app.config.update(load_config())
CORS(app)
app.teardown_appcontext(close_db)
configurar_erros(app)


@app.cli.command("init-db")
def inicializar_banco():
    criar_schema(get_db())

app.add_url_rule("/produtos", "listar_produtos", catalog.listar_produtos, methods=["GET"])
app.add_url_rule("/produtos/busca", "buscar_produtos", catalog.buscar_produtos, methods=["GET"])
app.add_url_rule("/produtos/<int:id>", "buscar_produto", catalog.buscar_produto, methods=["GET"])
app.add_url_rule("/produtos", "criar_produto", exige_acesso(admin=True)(catalog.criar_produto), methods=["POST"])
app.add_url_rule("/produtos/<int:id>", "atualizar_produto", exige_acesso(admin=True)(catalog.atualizar_produto), methods=["PUT"])
app.add_url_rule("/produtos/<int:id>", "deletar_produto", exige_acesso(admin=True)(catalog.deletar_produto), methods=["DELETE"])

app.add_url_rule("/usuarios", "listar_usuarios", exige_acesso(admin=True)(users.listar_usuarios), methods=["GET"])
app.add_url_rule("/usuarios/<int:id>", "buscar_usuario", exige_acesso(titular="id")(users.buscar_usuario), methods=["GET"])
app.add_url_rule("/usuarios", "criar_usuario", users.criar_usuario, methods=["POST"])
app.add_url_rule("/login", "login", identity.login, methods=["POST"])

app.add_url_rule("/pedidos", "criar_pedido", exige_acesso()(orders.criar_pedido), methods=["POST"])
app.add_url_rule("/pedidos", "listar_todos_pedidos", exige_acesso(admin=True)(orders.listar_todos_pedidos), methods=["GET"])
app.add_url_rule("/pedidos/usuario/<int:usuario_id>", "listar_pedidos_usuario",
                 exige_acesso(titular="usuario_id")(orders.listar_pedidos_usuario), methods=["GET"])
app.add_url_rule("/pedidos/<int:pedido_id>/status", "atualizar_status_pedido",
                 exige_acesso(admin=True)(orders.atualizar_status_pedido), methods=["PUT"])

app.add_url_rule("/relatorios/vendas", "relatorio_vendas", exige_acesso(admin=True)(reports.relatorio_vendas), methods=["GET"])

app.add_url_rule("/health", "health_check", system.health_check, methods=["GET"])

@app.route("/")
def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": "1.0.0",
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health"
        }
    })

app.add_url_rule(
    "/admin/reset-db", "reset_database", exige_acesso(admin=True)(system.reset_database), methods=["POST"],
)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with app.app_context():
        criar_schema(get_db())
    host = "127.0.0.1" if app.debug else "0.0.0.0"
    app.logger.info("Iniciando servidor na porta 5000")
    app.run(host=host, port=5000, debug=app.debug)
