from flask import jsonify

from database import banco_disponivel, limpar_banco
from errors import registrar_evento

def health_check():
    if not banco_disponivel():
        registrar_evento("banco_indisponivel", nivel="WARNING")
        return jsonify({"status": "erro"}), 500

    return jsonify({"status": "ok", "database": "connected", "versao": "1.0.0"}), 200

def reset_database():
    limpar_banco()
    registrar_evento("banco_resetado")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
