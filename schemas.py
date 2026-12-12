from pydantic import BaseModel, Field

class InsumoEntrada(BaseModel):
    insumo_id: int | None = None
    nome_avulso: str | None = None
    quantidade: float = Field(gt=0)

class ItemEntrada(BaseModel):
    modelo_id: int | None = None
    nome: str
    personalizado: bool = False
    quantidade: int = Field(ge=1)
    preco_unitario: float = Field(ge=0)
    observacao: str = ""
    insumos: list[InsumoEntrada] = []

class PedidoEntrada(BaseModel):
    cliente_nome: str
    cliente_telefone: str = ""
    evento_id: int | None = None
    data_entrega: str
    hora_entrega: str = ""
    status_entrega: str = "pendente"
    forma_pagamento: str = "a_definir"
    status_pagamento: str = "pagar_na_entrega"
    valor_total: float = Field(ge=0)
    valor_pago: float = Field(ge=0)
    observacoes: str = ""
    itens: list[ItemEntrada] = Field(min_length=1)
