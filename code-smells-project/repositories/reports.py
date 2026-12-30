from database import get_db


def resumo_vendas():
    return get_db().execute("""
        SELECT COUNT(*) AS total_pedidos, COALESCE(SUM(total), 0) AS faturamento,
               COUNT(CASE WHEN status = 'pendente' THEN 1 END) AS pendentes,
               COUNT(CASE WHEN status = 'aprovado' THEN 1 END) AS aprovados,
               COUNT(CASE WHEN status = 'cancelado' THEN 1 END) AS cancelados
        FROM pedidos
    """).fetchone()
