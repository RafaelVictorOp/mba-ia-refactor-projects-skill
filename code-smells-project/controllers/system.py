from flask import jsonify, request

from database import banco_disponivel, limpar_banco
from errors import EntradaInvalida, registrar_evento
from repositories.products import contar_produtos


def health_check():
    if not banco_disponivel():
        registrar_evento("banco_indisponivel", nivel="WARNING")
        return jsonify({"status": "erro"}), 500

    return jsonify({"status": "ok", "database": "connected", "versao": "1.0.0"}), 200

def reset_database():
    limpar_banco()
    registrar_evento("banco_resetado")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": "1.0.0",
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health"
        }
    })


def executar_query():
    dados = request.get_json(silent=True)
    sql = dados.get("sql") if isinstance(dados, dict) else None
    if not isinstance(sql, str) or not sql.strip():
        raise EntradaInvalida("Query não informada")

    # O texto seleciona uma operação fixa e nunca é enviado ao SQLite.
    consulta = " ".join(sql.split()).removesuffix(";").lower()
    if consulta != "select count(*) from produtos":
        raise EntradaInvalida("Consulta não permitida")
    return jsonify({"dados": [{"COUNT(*)": contar_produtos()}], "sucesso": True})
