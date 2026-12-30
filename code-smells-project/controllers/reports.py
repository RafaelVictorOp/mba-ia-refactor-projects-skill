from flask import jsonify

from services import reports

def relatorio_vendas():
    relatorio = reports.relatorio_vendas()
    return jsonify({"dados": relatorio, "sucesso": True}), 200
