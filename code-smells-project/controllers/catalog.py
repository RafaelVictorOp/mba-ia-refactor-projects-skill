from flask import jsonify, request

from errors import EntradaInvalida, registrar_evento
from repositories import products
from services import catalog as catalog_service

def listar_produtos():
    produtos = products.get_todos_produtos()

    return jsonify({"dados": produtos, "sucesso": True}), 200

def buscar_produto(id):
    produto = products.get_produto_por_id(id)
    if produto:
        return jsonify({"dados": produto, "sucesso": True}), 200
    else:
        return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404

def criar_produto():
    id = catalog_service.criar_produto(request.get_json())
    registrar_evento("produto_criado", produto_id=id)
    return jsonify({"dados": {"id": id}, "sucesso": True, "mensagem": "Produto criado"}), 201

def atualizar_produto(id):
    if not catalog_service.atualizar_produto(id, request.get_json()):
        return jsonify({"erro": "Produto não encontrado"}), 404

    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

def deletar_produto(id):
    if not catalog_service.deletar_produto(id):
        return jsonify({"erro": "Produto não encontrado"}), 404

    registrar_evento("produto_excluido", produto_id=id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

def buscar_produtos():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria", None)
    preco_min = request.args.get("preco_min", None)
    preco_max = request.args.get("preco_max", None)

    try:
        preco_min = float(preco_min) if preco_min else None
        preco_max = float(preco_max) if preco_max else None
    except ValueError:
        raise EntradaInvalida("Filtro de preço inválido") from None

    resultados = products.buscar_produtos(termo, categoria, preco_min, preco_max)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200
