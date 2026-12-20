import sqlite3
from contextlib import contextmanager

from flask import current_app, g


def get_db():
    if "db" not in g:
        db = sqlite3.connect(current_app.config.get("DATABASE", "loja.db"))
        db.row_factory = sqlite3.Row
        g.db = db
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transacao_de_escrita():
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        yield db


def banco_disponivel():
    try:
        return get_db().execute("SELECT 1").fetchone() is not None
    except sqlite3.Error:
        return False


def limpar_banco():
    with get_db() as db:
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
        db.execute("DELETE FROM produtos")
        db.execute("DELETE FROM usuarios")
