import os
import secrets
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import database
from schema import criar_schema
from seed import carregar_demo

SENHAS_DEMO = {
    variavel: secrets.token_urlsafe(24)
    for variavel in ("DEMO_ADMIN_PASSWORD", "DEMO_JOAO_PASSWORD", "DEMO_MARIA_PASSWORD")
}

with patch.dict(os.environ, {"SECRET_KEY": "test-only-secret", "FLASK_DEBUG": "0"}):
    from app import app


class ApiTestCase(unittest.TestCase):
    """Executa cada teste contra um banco SQLite novo e descartavel."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        config = patch.dict(app.config, TESTING=True, DATABASE=str(Path(self.temp_dir.name) / "test.db"))
        config.start()
        self.addCleanup(config.stop)
        self.client = app.test_client()
        with app.app_context():
            db = database.get_db()
            criar_schema(db)
            carregar_demo(db, SENHAS_DEMO)

    def login(self, email="joao@email.com", conta="DEMO_JOAO_PASSWORD"):
        response = self.client.post("/login", json={"email": email, "senha": SENHAS_DEMO[conta]})
        self.assertEqual(response.status_code, 200)
        return response

    def login_admin(self):
        return self.login(email="admin@loja.com", conta="DEMO_ADMIN_PASSWORD")

    def database_counts(self):
        with app.app_context():
            cursor = database.get_db().cursor()
            return {
                "produtos": cursor.execute("SELECT COUNT(*) FROM produtos").fetchone()[0],
                "usuarios": cursor.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0],
                "pedidos": cursor.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0],
                "itens": cursor.execute("SELECT COUNT(*) FROM itens_pedido").fetchone()[0],
            }
