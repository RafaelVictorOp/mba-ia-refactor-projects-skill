import os


def load_config():
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key or not secret_key.strip():
        raise RuntimeError("Defina a variável de ambiente SECRET_KEY.")

    return {
        "SECRET_KEY": secret_key,
        "DEBUG": os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes", "on"},
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.environ.get("SESSION_COOKIE_SECURE") == "1",
    }
