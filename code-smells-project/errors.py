import logging

from flask import current_app, jsonify, request
from werkzeug.exceptions import HTTPException


class EntradaInvalida(ValueError):
    pass


def registrar_evento(evento, *, nivel="INFO", **campos):
    current_app.logger.log(logging.getLevelName(nivel), "%s %s", evento, campos)


def configurar_erros(app):
    @app.errorhandler(EntradaInvalida)
    def entrada_invalida(erro):
        return jsonify({"erro": str(erro)}), 400

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        if isinstance(erro, HTTPException) and erro.code < 500:
            resposta = erro.get_response()
            resposta.set_data(app.json.dumps({"erro": erro.name}))
            resposta.mimetype = "application/json"
            return resposta
        registrar_evento(
            "falha_interna",
            nivel="ERROR",
            endpoint=request.endpoint,
            tipo=type(erro).__name__,
        )
        return jsonify({"erro": "Erro interno do servidor"}), 500
