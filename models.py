from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import String, Integer, Float, Boolean, Date, DateTime, Text, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base

class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120), default="Administradora")
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Insumo(Base):
    __tablename__ = "insumos"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(150), unique=True)
    categoria: Mapped[str] = mapped_column(String(30))
    unidade: Mapped[str] = mapped_column(String(30), default="un")
    preco_unitario_sugerido: Mapped[Decimal] = mapped_column(Numeric(10,2), default=0)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

class ModeloBuque(Base):
    __tablename__ = "modelos_buque"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    descricao: Mapped[str] = mapped_column(Text, default="")
    preco_padrao: Mapped[Decimal] = mapped_column(Numeric(10,2), default=0)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    ordem: Mapped[int] = mapped_column(Integer, default=0)
    receitas: Mapped[list["ModeloInsumo"]] = relationship(back_populates="modelo", cascade="all, delete-orphan")

class ModeloInsumo(Base):
    __tablename__ = "modelo_insumos"
    id: Mapped[int] = mapped_column(primary_key=True)
    modelo_id: Mapped[int] = mapped_column(ForeignKey("modelos_buque.id", ondelete="CASCADE"))
    insumo_id: Mapped[int] = mapped_column(ForeignKey("insumos.id"))
    quantidade: Mapped[float] = mapped_column(Float, default=1)
    modelo: Mapped[ModeloBuque] = relationship(back_populates="receitas")
    insumo: Mapped[Insumo] = relationship()

class Evento(Base):
    __tablename__ = "eventos"
    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(160))
    data_evento: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="aberto")
    observacoes: Mapped[str] = mapped_column(Text, default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    pedidos: Mapped[list["Pedido"]] = relationship(back_populates="evento")

class Pedido(Base):
    __tablename__ = "pedidos"
    id: Mapped[int] = mapped_column(primary_key=True)
    evento_id: Mapped[int | None] = mapped_column(ForeignKey("eventos.id"), nullable=True)
    cliente_nome: Mapped[str] = mapped_column(String(160))
    cliente_telefone: Mapped[str] = mapped_column(String(60), default="")
    data_entrega: Mapped[date] = mapped_column(Date)
    hora_entrega: Mapped[str] = mapped_column(String(10), default="")
    status_entrega: Mapped[str] = mapped_column(String(24), default="pendente")
    forma_pagamento: Mapped[str] = mapped_column(String(30), default="a_definir")
    status_pagamento: Mapped[str] = mapped_column(String(30), default="pagar_na_entrega")
    valor_total: Mapped[Decimal] = mapped_column(Numeric(10,2), default=0)
    valor_pago: Mapped[Decimal] = mapped_column(Numeric(10,2), default=0)
    observacoes: Mapped[str] = mapped_column(Text, default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    entregue_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    evento: Mapped[Evento | None] = relationship(back_populates="pedidos")
    itens: Mapped[list["PedidoItem"]] = relationship(back_populates="pedido", cascade="all, delete-orphan")

class PedidoItem(Base):
    __tablename__ = "pedido_itens"
    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id", ondelete="CASCADE"))
    modelo_id: Mapped[int | None] = mapped_column(ForeignKey("modelos_buque.id"), nullable=True)
    nome_item: Mapped[str] = mapped_column(String(160))
    eh_personalizado: Mapped[bool] = mapped_column(Boolean, default=False)
    quantidade_buques: Mapped[int] = mapped_column(Integer, default=1)
    preco_unitario: Mapped[Decimal] = mapped_column(Numeric(10,2), default=0)
    observacao_item: Mapped[str] = mapped_column(Text, default="")
    pedido: Mapped[Pedido] = relationship(back_populates="itens")
    insumos: Mapped[list["PedidoItemInsumo"]] = relationship(back_populates="item", cascade="all, delete-orphan")

class PedidoItemInsumo(Base):
    __tablename__ = "pedido_item_insumos"
    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_item_id: Mapped[int] = mapped_column(ForeignKey("pedido_itens.id", ondelete="CASCADE"))
    insumo_id: Mapped[int | None] = mapped_column(ForeignKey("insumos.id"), nullable=True)
    nome_insumo_avulso: Mapped[str | None] = mapped_column(String(160), nullable=True)
    quantidade_por_buque: Mapped[float] = mapped_column(Float, default=1)
    item: Mapped[PedidoItem] = relationship(back_populates="insumos")
    insumo: Mapped[Insumo | None] = relationship()
