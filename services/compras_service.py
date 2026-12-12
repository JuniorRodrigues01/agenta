from collections import defaultdict
from models import Pedido, PedidoItemInsumo, PedidoItem

def calcular_compras(db, evento_id=None, inicio=None, fim=None, incluir_entregues=False):
    query = db.query(Pedido).filter(Pedido.status_entrega.in_(["pendente", "em_producao", "entregue"] if incluir_entregues else ["pendente", "em_producao"]))
    if evento_id: query = query.filter(Pedido.evento_id == evento_id)
    if inicio: query = query.filter(Pedido.data_entrega >= inicio)
    if fim: query = query.filter(Pedido.data_entrega <= fim)
    pedidos = query.all(); totals = defaultdict(float); details = defaultdict(list); cats = {}
    for pedido in pedidos:
        for item in pedido.itens:
            for ins in item.insumos:
                name = ins.insumo.nome if ins.insumo else (ins.nome_insumo_avulso or "Item avulso").strip()
                key = ("id", ins.insumo_id) if ins.insumo_id else ("name", " ".join(name.casefold().split()))
                totals[key] += ins.quantidade_por_buque * item.quantidade_buques
                details[key].append({"cliente": pedido.cliente_nome, "data": pedido.data_entrega.strftime("%d/%m/%Y"), "evento": pedido.evento.nome if pedido.evento else "Avulso", "item": f"{item.quantidade_buques}x {item.nome_item}"})
                cats[key] = (name, ins.insumo.categoria if ins.insumo else "extra", ins.insumo.unidade if ins.insumo else "un")
    result = {"flores": [], "chocolates": [], "complementos": [], "extras": []}
    for key, total in totals.items():
        name, category, unit = cats[key]
        group = "flores" if category == "flor" else "chocolates" if category == "chocolate" else "complementos" if category in ("complemento", "embalagem") else "extras"
        result[group].append({"key": str(key), "nome": name, "total": total, "unidade": unit, "pedidos": details[key]})
    for v in result.values(): v.sort(key=lambda x: x["nome"].casefold())
    return result
