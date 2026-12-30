from errors import EntradaInvalida
from repositories import users


def cadastrar_usuario(dados):
    if not isinstance(dados, dict) or not dados:
        raise EntradaInvalida("Dados inválidos")

    nome, email, senha = (dados.get(campo) for campo in ("nome", "email", "senha"))
    if not all(isinstance(valor, str) and valor for valor in (nome, email, senha)):
        raise EntradaInvalida("Nome, email e senha são obrigatórios")
    return users.criar_usuario(nome, email, senha)


def autenticar_usuario(dados):
    if not isinstance(dados, dict):
        raise EntradaInvalida("Email e senha são obrigatórios")

    email, senha = (dados.get(campo) for campo in ("email", "senha"))
    if not all(isinstance(valor, str) and valor for valor in (email, senha)):
        raise EntradaInvalida("Email e senha são obrigatórios")
    return users.login_usuario(email, senha)


def pode_acessar_usuario(ator, usuario_id):
    return ator["tipo"] == "admin" or str(ator["id"]) == str(usuario_id)
