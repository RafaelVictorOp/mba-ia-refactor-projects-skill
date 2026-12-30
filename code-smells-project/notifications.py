from errors import registrar_evento


def notificar_pedido_criado(pedido_id):
    registrar_evento(
        "pedido_criado_notificacao_simulada",
        pedido_id=pedido_id,
        canais=("email", "sms", "push"),
    )


def notificar_status_pedido(pedido_id, status):
    if status in {"aprovado", "cancelado"}:
        registrar_evento("pedido_status_notificacao_simulada", pedido_id=pedido_id, status=status)
