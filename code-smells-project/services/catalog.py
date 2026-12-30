from errors import EntradaInvalida
from repositories import products


class ProdutoInvalido(EntradaInvalida):
    pass


def dados_produto(dados):
    if not isinstance(dados, dict) or not dados:
        raise ProdutoInvalido("Dados inválidos")
    for campo, mensagem in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ProdutoInvalido(mensagem)
    nome, preco, estoque = dados["nome"], dados["preco"], dados["estoque"]
    if not isinstance(nome, str) or type(preco) not in (float, int) or type(estoque) is not int:
        raise ProdutoInvalido("Dados inválidos")
    if preco < 0:
        raise ProdutoInvalido("Preço não pode ser negativo")
    if estoque < 0:
        raise ProdutoInvalido("Estoque não pode ser negativo")
    if len(nome) < 2:
        raise ProdutoInvalido("Nome muito curto")
    if len(nome) > 200:
        raise ProdutoInvalido("Nome muito longo")
    categorias = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
    categoria = dados.get("categoria", "geral")
    if categoria not in categorias:
        raise ProdutoInvalido(f"Categoria inválida. Válidas: {categorias}")
    return dict(nome=nome, preco=preco, estoque=estoque, descricao=dados.get("descricao", ""), categoria=categoria)


def criar_produto(dados):
    return products.criar_produto(**dados_produto(dados))


def atualizar_produto(produto_id, dados):
    if products.get_produto_por_id(produto_id) is None:
        return False
    products.atualizar_produto(produto_id, **dados_produto(dados))
    return True


def deletar_produto(produto_id):
    if products.get_produto_por_id(produto_id) is None:
        return False
    products.deletar_produto(produto_id)
    return True
