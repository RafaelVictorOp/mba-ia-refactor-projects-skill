import logging

from flask import Flask
from flask_cors import CORS

from routes import api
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


app.register_blueprint(api)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with app.app_context():
        criar_schema(get_db())
    host = app.config["HOST"]
    port = app.config["PORT"]
    app.logger.info("Iniciando servidor na porta %s", port)
    app.run(host=host, port=port, debug=app.debug)
