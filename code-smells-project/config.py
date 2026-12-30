import os


def database_path():
    return os.environ.get("DATABASE", "loja.db")


def load_config():
    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key or not secret_key.strip():
        raise RuntimeError("Defina a variável de ambiente SECRET_KEY.")

    debug = os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes", "on"}
    return {
        "SECRET_KEY": secret_key,
        "DEBUG": debug,
        "HOST": "127.0.0.1" if debug else os.environ.get("HOST", "0.0.0.0"),
        "PORT": int(os.environ.get("PORT", "5000")),
        "DATABASE": database_path(),
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.environ.get("SESSION_COOKIE_SECURE") == "1",
    }
