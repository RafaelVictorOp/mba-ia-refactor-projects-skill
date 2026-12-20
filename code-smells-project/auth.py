from functools import wraps

from flask import g, jsonify, request, session

from repositories.users import get_usuario_por_id
from services.users import pode_acessar_usuario


def origem_permitida():
    origem = request.headers.get("Origin")
    return origem is None or origem == request.host_url.rstrip("/")


def acesso_negado():
    return jsonify({"erro": "Acesso negado", "sucesso": False}), 403


def exige_acesso(*, admin=False, titular=None):
    def decorar(view):
        @wraps(view)
        def protegida(*args, **kwargs):
            usuario_id = session.get("usuario_id")
            g.usuario = get_usuario_por_id(usuario_id) if usuario_id is not None else None
            if g.usuario is None:
                session.clear()
                return jsonify({"erro": "Autenticação obrigatória", "sucesso": False}), 401

            papel = g.usuario["tipo"]
            if papel not in {"admin", "cliente"} or (admin and papel != "admin"):
                return acesso_negado()
            if titular is not None and not pode_acessar_usuario(g.usuario, kwargs[titular]):
                return acesso_negado()
            if request.method not in {"GET", "HEAD", "OPTIONS"} and not origem_permitida():
                return acesso_negado()
            return view(*args, **kwargs)

        return protegida

    return decorar
