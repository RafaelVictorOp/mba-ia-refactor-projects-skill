"""Carga explícita de dados de demonstração."""

import os
import sqlite3
from contextlib import closing

from werkzeug.security import generate_password_hash

from config import database_path
from schema import criar_schema


USUARIOS_DEMO = (
    ("Admin", "admin@loja.com", "admin", "DEMO_ADMIN_PASSWORD"),
    ("João Silva", "joao@email.com", "cliente", "DEMO_JOAO_PASSWORD"),
    ("Maria Santos", "maria@email.com", "cliente", "DEMO_MARIA_PASSWORD"),
)


def carregar_demo(db, senhas=None):
    senhas = senhas or {}
    usuarios = [
        (nome, email, generate_password_hash(senhas[variavel]), tipo)
        for nome, email, tipo, variavel in USUARIOS_DEMO
        if senhas.get(variavel)
    ]
    with db:
        db.execute("BEGIN IMMEDIATE")
        produtos = [
            ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
            ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
            ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
            ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
            ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
            ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
            ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
            ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
            ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
            ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
        ]
        db.executemany("""
            INSERT INTO produtos (nome, descricao, preco, estoque, categoria)
            SELECT ?, ?, ?, ?, ? WHERE NOT EXISTS (SELECT 1 FROM produtos WHERE nome = ?)
        """, [(*produto, produto[0]) for produto in produtos])
        for nome, email, senha_hash, tipo in usuarios:
            existente = db.execute("""
                SELECT id FROM usuarios WHERE email = ? AND tipo = ? ORDER BY id LIMIT 1
            """, (email, tipo)).fetchone()
            if existente is None:
                db.execute("""
                    INSERT INTO usuarios (nome, email, senha_hash, tipo) VALUES (?, ?, ?, ?)
                """, (nome, email, senha_hash, tipo))
            else:
                db.execute("""
                    UPDATE usuarios SET senha_hash = ?
                    WHERE id = ? AND senha IS NULL AND senha_hash IS NULL
                """, (senha_hash, existente[0]))



if __name__ == "__main__":
    with closing(sqlite3.connect(database_path())) as db:
        criar_schema(db)
        carregar_demo(db, os.environ)
