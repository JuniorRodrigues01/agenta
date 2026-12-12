from datetime import datetime
from decimal import Decimal
from models import Pedido, PedidoItem, PedidoItemInsumo, ModeloBuque

def save_pedido(db, payload, pedido=None):
    if pedido is None: pedido = Pedido()
    for key in ("cliente_nome", "cliente_telefone", "evento_id", "hora_entrega", "status_entrega", "forma_pagamento", "status_pagamento", "observacoes"):
        setattr(pedido, key, getattr(payload, key))
    pedido.data_entrega = datetime.strptime(payload.data_entrega, "%Y-%m-%d").date()
    pedido.valor_total = Decimal(str(payload.valor_total))
    pedido.valor_pago = Decimal(str(payload.valor_total if payload.status_pagamento == "pago" else 0 if payload.status_pagamento == "pagar_na_entrega" else payload.valor_pago))
    if pedido.id:
        pedido.itens.clear()
    db.add(pedido); db.flush()
    for entrada in payload.itens:
        item = PedidoItem(pedido_id=pedido.id, modelo_id=entrada.modelo_id, nome_item=entrada.nome, eh_personalizado=entrada.personalizado, quantidade_buques=entrada.quantidade, preco_unitario=Decimal(str(entrada.preco_unitario)), observacao_item=entrada.observacao)
        db.add(item); db.flush()
        recipe = []
        if entrada.modelo_id:
            modelo = db.get(ModeloBuque, entrada.modelo_id)
            if modelo:
                recipe.extend((r.insumo_id, None, r.quantidade) for r in modelo.receitas)
        recipe.extend((x.insumo_id, x.nome_avulso, x.quantidade) for x in entrada.insumos)
        for insumo_id, nome, qtd in recipe:
            db.add(PedidoItemInsumo(pedido_item_id=item.id, insumo_id=insumo_id, nome_insumo_avulso=nome, quantidade_por_buque=qtd))
    db.commit(); db.refresh(pedido)
    return pedido
