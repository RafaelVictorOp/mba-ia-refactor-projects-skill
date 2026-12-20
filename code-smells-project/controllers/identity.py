from flask import jsonify, request, session

from auth import acesso_negado, origem_permitida
from services.users import autenticar_usuario

def login():
    if not origem_permitida():
        return acesso_negado()

    session.clear()
    usuario = autenticar_usuario(request.get_json(silent=True))
    if usuario:
        session["usuario_id"] = usuario["id"]
        return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
    return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
