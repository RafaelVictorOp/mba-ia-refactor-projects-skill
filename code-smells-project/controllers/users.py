from flask import jsonify, request

from errors import registrar_evento
from repositories import users
from services import users as user_service

def listar_usuarios():
    usuarios = users.get_todos_usuarios()

    return jsonify({"dados": usuarios, "sucesso": True}), 200

def buscar_usuario(id):
    usuario = users.get_usuario_por_id(id)
    if usuario:
        return jsonify({"dados": usuario, "sucesso": True}), 200
    else:
        return jsonify({"erro": "Usuário não encontrado"}), 404

def criar_usuario():
    id = user_service.cadastrar_usuario(request.get_json())
    registrar_evento("usuario_criado", usuario_id=id)
    return jsonify({"dados": {"id": id}, "sucesso": True}), 201
