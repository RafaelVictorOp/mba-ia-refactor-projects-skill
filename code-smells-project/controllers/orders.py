from flask import g, jsonify, request

from auth import acesso_negado
from repositories import orders
from services import orders as order_service

def criar_pedido():
    try:
        resultado = order_service.criar_pedido_para(request.get_json(silent=True), g.usuario)
    except order_service.PedidoNaoAutorizado:
        return acesso_negado()

    if "erro" in resultado:
        return jsonify({"erro": resultado["erro"], "sucesso": False}), 400

    return jsonify({
        "dados": resultado,
        "sucesso": True,
        "mensagem": "Pedido criado com sucesso"
    }), 201

def listar_pedidos_usuario(usuario_id):
    pedidos = orders.get_pedidos_usuario(usuario_id)
    return jsonify({"dados": pedidos, "sucesso": True}), 200

def listar_todos_pedidos():
    pedidos = orders.get_todos_pedidos()
    return jsonify({"dados": pedidos, "sucesso": True}), 200

def atualizar_status_pedido(pedido_id):
    dados = request.get_json()
    novo_status = dados.get("status") if isinstance(dados, dict) else None
    order_service.atualizar_status_pedido(pedido_id, novo_status)

    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
