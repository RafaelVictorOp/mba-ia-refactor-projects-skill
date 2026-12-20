from hmac import compare_digest

from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db


_USUARIOS_PUBLICOS = "SELECT id, nome, email, tipo, criado_em FROM usuarios"


def get_todos_usuarios():
    return [dict(row) for row in get_db().execute(_USUARIOS_PUBLICOS)]


def get_usuario_por_id(id):
    row = get_db().execute(_USUARIOS_PUBLICOS + " WHERE id = ?", (id,)).fetchone()
    return dict(row) if row is not None else None


def login_usuario(email, senha):
    db = get_db()
    candidatos = db.execute("""
        SELECT id, nome, email, tipo, senha, senha_hash
        FROM usuarios WHERE email = ? ORDER BY id
    """, (email,)).fetchall()
    for usuario in candidatos:
        if usuario["senha_hash"] is not None:
            valida = check_password_hash(usuario["senha_hash"], senha)
        else:
            valida = migrar_senha_legada(db, usuario, senha)
        if valida:
            return {campo: usuario[campo] for campo in ("id", "nome", "email", "tipo")}
    return None


def migrar_senha_legada(db, usuario, senha):
    senha_legada = usuario["senha"]
    if not isinstance(senha_legada, str) or not compare_digest(senha_legada.encode(), senha.encode()):
        return False

    novo_hash = generate_password_hash(senha)
    with db:
        alterado = db.execute("""
            UPDATE usuarios SET senha = NULL, senha_hash = ?
            WHERE id = ? AND senha = ? AND senha_hash IS NULL
        """, (novo_hash, usuario["id"], senha_legada))
    if alterado.rowcount:
        return True

    # Outro login pode ter migrado a senha enquanto o hash era calculado.
    atual = db.execute("SELECT senha_hash FROM usuarios WHERE id = ?", (usuario["id"],)).fetchone()
    return bool(atual and atual["senha_hash"] and check_password_hash(atual["senha_hash"], senha))


def criar_usuario(nome, email, senha, tipo="cliente"):
    db = get_db()
    with db:
        cursor = db.execute(
            "INSERT INTO usuarios (nome, email, senha_hash, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid
