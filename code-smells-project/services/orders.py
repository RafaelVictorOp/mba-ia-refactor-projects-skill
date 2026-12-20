from database import transacao_de_escrita
from errors import EntradaInvalida
from notifications import notificar_pedido_criado, notificar_status_pedido
from repositories import orders, products
from services.users import pode_acessar_usuario


STATUS_PERMITIDOS = ("pendente", "aprovado", "enviado", "entregue", "cancelado")


class PedidoNaoAutorizado(Exception):
    pass


def criar_pedido_para(dados, ator):
    if not isinstance(dados, dict) or not dados:
        raise EntradaInvalida("Dados inválidos")

    usuario_id = dados.get("usuario_id")
    if usuario_id is None:
        raise EntradaInvalida("Usuario ID é obrigatório")
    if type(usuario_id) is not int or not 0 < usuario_id < 2**63:
        raise EntradaInvalida("Usuario ID inválido")
    if not pode_acessar_usuario(ator, usuario_id):
        raise PedidoNaoAutorizado

    itens = dados.get("itens", [])
    if itens == []:
        raise EntradaInvalida("Pedido deve ter pelo menos 1 item")

    resultado = criar_pedido(usuario_id, itens)
    if "pedido_id" in resultado:
        notificar_pedido_criado(resultado["pedido_id"])
    return resultado


def criar_pedido(usuario_id, itens):
    if not isinstance(itens, list):
        return {"erro": "Itens inválidos"}
    if not itens:
        return {"erro": "Pedido deve ter pelo menos 1 item"}
    for item in itens:
        if not isinstance(item, dict):
            return {"erro": "Item inválido"}
        produto_id = item.get("produto_id")
        if type(produto_id) is not int or not 0 < produto_id < 2**63:
            return {"erro": "Produto ID inválido"}
        quantidade = item.get("quantidade")
        if type(quantidade) is not int or quantidade <= 0:
            return {"erro": "Quantidade inválida"}

    with transacao_de_escrita() as db:
        total = 0
        linhas = []
        reservado = {}
        for item in itens:
            produto_id = item["produto_id"]
            quantidade = item["quantidade"]
            produto = products.get_produto_por_id(produto_id)
            if produto is None:
                return {"erro": f"Produto {produto_id} não encontrado"}
            chave = produto["id"]
            reservado[chave] = reservado.get(chave, 0) + quantidade
            if reservado[chave] > produto["estoque"]:
                return {"erro": "Estoque insuficiente para " + produto["nome"]}
            total += quantidade * produto["preco"]
            linhas.append((chave, quantidade, produto["preco"]))
        pedido_id = orders.registrar_pedido(db, usuario_id, linhas, total)
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status_pedido(pedido_id, novo_status):
    if novo_status not in STATUS_PERMITIDOS:
        raise EntradaInvalida("Status inválido")

    orders.atualizar_status_pedido(pedido_id, novo_status)
    notificar_status_pedido(pedido_id, novo_status)
