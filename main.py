from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from fastapi import FastAPI, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from database import Base, engine, get_db
from config import SECRET_KEY, ADMIN_EMAIL, ADMIN_PASSWORD, ATELIER_NAME, HTTPS_ONLY
from models import *
from auth import hash_password, verify_password, require_user
from schemas import PedidoEntrada
from services.pedidos_service import save_pedido
from services.compras_service import calcular_compras

app = FastAPI(title="Flore Presentear")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY, https_only=HTTPS_ONLY, same_site="lax", max_age=60*60*24*30)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def seed():
    Base.metadata.create_all(bind=engine)
    from database import SessionLocal
    db = SessionLocal()
    try:
        if not db.query(Usuario).first(): db.add(Usuario(nome="Administradora", email=ADMIN_EMAIL, senha_hash=hash_password(ADMIN_PASSWORD)))
        if not db.query(Insumo).first():
            names = [("Rosa Vermelha","flor","un",7),("Girassol","flor","un",10),("Bombom Ouro Branco","chocolate","un",2),("Kit-Kat","chocolate","un",5),("Sonho de Valsa","chocolate","un",2),("Gypsophila (Mosquitinho)","complemento","porção",3),("Tango","complemento","porção",3),("Embalagem Personalizada","embalagem","un",5),("Cartão Personalizado","extra","un",3)]
            for n,c,u,p in names: db.add(Insumo(nome=n,categoria=c,unidade=u,preco_unitario_sugerido=Decimal(p)))
            db.flush()
            ins = {x.nome:x.id for x in db.query(Insumo).all()}
            recipes = [
                ("Opção 1",28,{"Rosa Vermelha":2,"Gypsophila (Mosquitinho)":1,"Tango":1,"Embalagem Personalizada":1}),
                ("Opção 2",30,{"Rosa Vermelha":2,"Bombom Ouro Branco":1,"Gypsophila (Mosquitinho)":1,"Tango":1,"Embalagem Personalizada":1}),
                ("Opção 3",37,{"Rosa Vermelha":3,"Gypsophila (Mosquitinho)":1,"Tango":1,"Embalagem Personalizada":1}),
                ("Opção 4",42,{"Rosa Vermelha":3,"Bombom Ouro Branco":3,"Gypsophila (Mosquitinho)":1,"Tango":1,"Embalagem Personalizada":1}),
                ("Opção 5",47,{"Rosa Vermelha":4,"Gypsophila (Mosquitinho)":1,"Tango":1,"Embalagem Personalizada":1}),
                ("Opção 6",52,{"Rosa Vermelha":4,"Kit-Kat":1,"Gypsophila (Mosquitinho)":1,"Tango":1,"Embalagem Personalizada":1})]
            for i,(n,p,rec) in enumerate(recipes,1):
                m=ModeloBuque(nome=n,descricao="Receita clássica do atelier",preco_padrao=Decimal(p),ordem=i); db.add(m); db.flush()
                for name,q in rec.items(): db.add(ModeloInsumo(modelo_id=m.id,insumo_id=ins[name],quantidade=q))
        db.commit()
    finally: db.close()

@app.on_event("startup")
def startup(): seed()

def page(request, name, db, **ctx):
    user=require_user(request,db)
    return templates.TemplateResponse(request=request, name=name, context={"request":request,"user":user,"atelier":ATELIER_NAME,"today":date.today(),**ctx})

def pedido_eventos(db, incluir=None):
    eventos=db.query(Evento).filter_by(status="aberto").order_by(Evento.data_evento,Evento.nome).all()
    if incluir and all(e.id!=incluir.id for e in eventos): eventos.insert(0,incluir)
    return eventos,[{"id":e.id,"nome":e.nome} for e in eventos]

def pedido_catalogo(db):
    modelos=db.query(ModeloBuque).filter_by(ativo=True).order_by(ModeloBuque.ordem).all()
    data=[]
    for m in modelos:
        receita=[]
        for r in m.receitas:
            if r.insumo and r.insumo.ativo:
                receita.append({"insumo_id":r.insumo_id,"nome":r.insumo.nome,"unidade":r.insumo.unidade,"quantidade":r.quantidade})
        data.append({"id":m.id,"nome":m.nome,"preco":float(m.preco_padrao),"receita":receita})
    insumos=db.query(Insumo).filter_by(ativo=True).order_by(Insumo.categoria,Insumo.nome).all()
    insumo_data=[{"id":i.id,"nome":i.nome,"unidade":i.unidade,"preco":float(i.preco_unitario_sugerido)} for i in insumos]
    return modelos,data,insumos,insumo_data

@app.get("/login", response_class=HTMLResponse)
def login_page(request:Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"request":request,"atelier":ATELIER_NAME,"error":None})

@app.post("/login")
def login(request:Request,email:str=Form(...),senha:str=Form(...),db:Session=Depends(get_db)):
    user=db.query(Usuario).filter(func.lower(Usuario.email)==email.strip().lower()).first()
    if not user or not verify_password(senha,user.senha_hash): return templates.TemplateResponse(request=request, name="login.html", context={"request":request,"atelier":ATELIER_NAME,"error":"E-mail ou senha não conferem."},status_code=401)
    request.session["user_id"]=user.id
    return RedirectResponse("/",status_code=303)

@app.get("/sair")
def logout(request:Request): request.session.clear(); return RedirectResponse("/login",status_code=303)

@app.get("/")
def agenda(request:Request,db:Session=Depends(get_db)):
    require_user(request,db)
    pedidos=db.query(Pedido).options(joinedload(Pedido.itens),joinedload(Pedido.evento)).order_by(Pedido.data_entrega,Pedido.hora_entrega).all()
    active=[p for p in pedidos if p.status_entrega in ("pendente","em_producao")]
    overdue=[p for p in active if p.data_entrega<date.today()]
    total=sum((p.valor_total for p in pedidos if p.status_entrega!="cancelado"),Decimal(0)); recebido=sum((p.valor_pago for p in pedidos if p.status_entrega!="cancelado"),Decimal(0))
    return page(request,"agenda.html",db,pedidos=pedidos,active=active,overdue=overdue,total=total,recebido=recebido,eventos=db.query(Evento).order_by(Evento.nome).all())

@app.get("/pedidos/novo")
def pedido_novo(request:Request,db:Session=Depends(get_db)):
    modelos,modelo_data,insumos,insumo_data=pedido_catalogo(db)
    eventos,eventos_data=pedido_eventos(db)
    return page(request,"pedido_form.html",db,pedido=None,initial=None,initial_items=[],eventos=eventos,eventos_data=eventos_data,modelos=modelos,modelo_data=modelo_data,insumos=insumos,insumo_data=insumo_data)

@app.get("/pedidos/{pedido_id}/editar")
def pedido_editar(pedido_id:int,request:Request,db:Session=Depends(get_db)):
    p=db.get(Pedido,pedido_id)
    if not p: raise HTTPException(404)
    initial={"cliente_nome":p.cliente_nome,"cliente_telefone":p.cliente_telefone,"evento_id":p.evento_id or "","data_entrega":p.data_entrega.isoformat(),"hora_entrega":p.hora_entrega,"forma_pagamento":p.forma_pagamento,"status_pagamento":p.status_pagamento,"status_entrega":p.status_entrega,"valor_total":float(p.valor_total),"valor_pago":float(p.valor_pago),"observacoes":p.observacoes}
    items=[]
    for it in p.itens:
        frozen=[{"insumo_id":x.insumo_id,"nome_avulso":x.nome_insumo_avulso,"quantidade":x.quantidade_por_buque} for x in it.insumos]
        items.append({"modelo_id":it.modelo_id,"nome":it.nome_item,"personalizado":it.eh_personalizado,"quantidade":it.quantidade_buques,"preco_unitario":float(it.preco_unitario),"observacao":it.observacao_item,"insumos":frozen if it.eh_personalizado else [],"snapshot_insumos":frozen})
    modelos,modelo_data,insumos,insumo_data=pedido_catalogo(db)
    eventos,eventos_data=pedido_eventos(db,p.evento)
    return page(request,"pedido_form.html",db,pedido=p,initial=initial,initial_items=items,eventos=eventos,eventos_data=eventos_data,modelos=modelos,modelo_data=modelo_data,insumos=insumos,insumo_data=insumo_data)

@app.post("/api/pedidos")
async def pedido_salvar(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); data=await request.json(); payload=PedidoEntrada.model_validate(data)
    pedido=save_pedido(db,payload)
    return {"ok":True,"id":pedido.id}

@app.put("/api/pedidos/{pedido_id}")
async def pedido_atualizar(pedido_id:int,request:Request,db:Session=Depends(get_db)):
    require_user(request,db); p=db.get(Pedido,pedido_id)
    if not p: raise HTTPException(404)
    payload=PedidoEntrada.model_validate(await request.json()); save_pedido(db,payload,p)
    return {"ok":True,"id":p.id}

@app.post("/api/pedidos/{pedido_id}/{acao}")
def pedido_acao(pedido_id:int,acao:str,request:Request,db:Session=Depends(get_db)):
    require_user(request,db); p=db.get(Pedido,pedido_id)
    if not p: raise HTTPException(404)
    if acao=="entregar": p.status_entrega="entregue"; p.entregue_em=datetime.utcnow()
    elif acao=="cancelar": p.status_entrega="cancelado"
    elif acao=="quitar": p.status_pagamento="pago"; p.valor_pago=p.valor_total
    elif acao=="excluir": db.delete(p); db.commit(); return {"ok":True}
    else: raise HTTPException(400,"Ação inválida")
    db.commit(); return {"ok":True}

@app.get("/compras")
def compras(request:Request,evento_id:str|None=None,inicio:str|None=None,fim:str|None=None,incluir_entregues:bool=False,db:Session=Depends(get_db)):
    require_user(request,db)
    evento_filter=int(evento_id) if evento_id and evento_id.strip() else None
    parse=lambda value:date.fromisoformat(value) if value else None
    pedidos_atrasados=db.query(Pedido).filter(Pedido.status_entrega.in_(["pendente","em_producao"]),Pedido.data_entrega<date.today()).count()
    return page(request,"compras.html",db,compras=calcular_compras(db,evento_filter,parse(inicio),parse(fim),incluir_entregues),eventos=db.query(Evento).filter_by(status="aberto").all(),evento_id=evento_filter,inicio=inicio or "",fim=fim or "",incluir_entregues=incluir_entregues,overdue=pedidos_atrasados)
@app.get("/simulador")
def simulador(request:Request,db:Session=Depends(get_db)): return page(request,"simulador.html",db,modelos=db.query(ModeloBuque).filter_by(ativo=True).order_by(ModeloBuque.ordem).all(),insumos=db.query(Insumo).filter_by(ativo=True).all())

@app.get("/eventos")
def eventos(request:Request,db:Session=Depends(get_db)): return page(request,"eventos.html",db,eventos=db.query(Evento).order_by(Evento.data_evento.desc()).all())

@app.post("/api/eventos")
async def evento_novo(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); d=await request.json(); e=Evento(nome=d["nome"],data_evento=date.fromisoformat(d["data_evento"]) if d.get("data_evento") else None,observacoes=d.get("observacoes","")); db.add(e); db.commit(); return {"id":e.id,"nome":e.nome}

@app.post("/api/eventos/{evento_id}/encerrar")
async def evento_encerrar(evento_id:int,request:Request,db:Session=Depends(get_db)):
    require_user(request,db); d=await request.json(); e=db.get(Evento,evento_id)
    if not e: raise HTTPException(404)
    e.status="encerrado"
    if d.get("entregar",True):
        for p in e.pedidos:
            if p.status_entrega in ("pendente","em_producao"): p.status_entrega="entregue"; p.entregue_em=datetime.utcnow()
    db.commit(); return {"ok":True}

@app.post("/api/eventos/{evento_id}/reabrir")
def evento_reabrir(evento_id:int,request:Request,db:Session=Depends(get_db)):
    require_user(request,db); e=db.get(Evento,evento_id)
    if not e: raise HTTPException(404)
    e.status="aberto"; db.commit(); return {"ok":True}

@app.get("/catalogo")
def catalogo(request:Request,db:Session=Depends(get_db)):
    return page(request,"catalogo.html",db,modelos=db.query(ModeloBuque).order_by(ModeloBuque.ordem).all(),insumos=db.query(Insumo).order_by(Insumo.categoria,Insumo.nome).all())

@app.post("/api/insumos")
async def insumo_novo(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); d=await request.json(); i=Insumo(nome=d["nome"],categoria=d["categoria"],unidade=d.get("unidade","un"),preco_unitario_sugerido=Decimal(str(d.get("preco",0)))); db.add(i); db.commit(); return {"ok":True}

@app.post("/api/modelos")
async def modelo_novo(request:Request,db:Session=Depends(get_db)):
    require_user(request,db); d=await request.json(); m=ModeloBuque(nome=d["nome"],descricao=d.get("descricao",""),preco_padrao=Decimal(str(d.get("preco",0))),ordem=99); db.add(m); db.flush();
    for r in d.get("receita",[]): db.add(ModeloInsumo(modelo_id=m.id,insumo_id=int(r["insumo_id"]),quantidade=float(r["quantidade"])))
    db.commit(); return {"ok":True}

@app.put("/api/catalogo/{tipo}/{item_id}")
async def catalogo_editar(tipo:str,item_id:int,request:Request,db:Session=Depends(get_db)):
    require_user(request,db); d=await request.json()
    nome=str(d.get("nome","")).strip()
    if not nome: raise HTTPException(422,"Informe um nome.")
    try: preco=Decimal(str(d.get("preco",0)))
    except Exception: raise HTTPException(422,"Informe um preço válido.")
    if not preco.is_finite() or preco<0: raise HTTPException(422,"O preço não pode ser negativo.")
    if tipo=="insumo":
        item=db.get(Insumo,item_id)
        if not item: raise HTTPException(404,"Insumo não encontrado")
        duplicate=db.query(Insumo).filter(func.lower(Insumo.nome)==nome.lower(),Insumo.id!=item_id).first()
        if duplicate: raise HTTPException(409,"Já existe um insumo com esse nome.")
        categoria=d.get("categoria")
        if categoria not in ("flor","chocolate","complemento","embalagem","extra"): raise HTTPException(422,"Escolha uma categoria válida.")
        unidade=str(d.get("unidade","un")).strip()
        if not unidade: raise HTTPException(422,"Informe a unidade de medida.")
        item.nome=nome; item.categoria=categoria; item.unidade=unidade; item.preco_unitario_sugerido=preco; item.ativo=True
    elif tipo=="modelo":
        item=db.get(ModeloBuque,item_id)
        if not item: raise HTTPException(404,"Modelo não encontrado")
        receita=d.get("receita")
        novos=[]
        for r in receita or []:
            insumo_id=int(r.get("insumo_id",0)); quantidade=float(r.get("quantidade",0))
            if quantidade<0: raise HTTPException(422,"As quantidades da receita não podem ser negativas.")
            if quantidade>0:
                if not db.get(Insumo,insumo_id): raise HTTPException(422,"Um insumo da receita não existe mais.")
                novos.append(ModeloInsumo(insumo_id=insumo_id,quantidade=quantidade))
        if receita is not None and not novos: raise HTTPException(422,"Adicione pelo menos um insumo à receita.")
        item.nome=nome; item.descricao=str(d.get("descricao","")).strip(); item.preco_padrao=preco; item.ativo=True
        if receita is not None:
            item.receitas.clear(); db.flush(); item.receitas.extend(novos)
    else: raise HTTPException(400,"Tipo inválido")
    db.commit(); return {"ok":True}

@app.delete("/api/catalogo/{tipo}/{item_id}")
def catalogo_remover(tipo:str,item_id:int,request:Request,db:Session=Depends(get_db)):
    require_user(request,db)
    if tipo=="insumo":
        item=db.get(Insumo,item_id)
        if not item: raise HTTPException(404,"Insumo não encontrado")
        usado_modelo=db.query(ModeloInsumo).filter_by(insumo_id=item.id).first()
        usado_pedido=db.query(PedidoItemInsumo).filter_by(insumo_id=item.id).first()
        if usado_modelo or usado_pedido: item.ativo=False; resultado="desativado"
        else: db.delete(item); resultado="removido"
    elif tipo=="modelo":
        item=db.get(ModeloBuque,item_id)
        if not item: raise HTTPException(404,"Modelo não encontrado")
        usado=db.query(PedidoItem).filter_by(modelo_id=item.id).first()
        if usado: item.ativo=False; resultado="desativado"
        else: db.delete(item); resultado="removido"
    else: raise HTTPException(400,"Tipo inválido")
    db.commit(); return {"ok":True,"resultado":resultado}


@app.post("/api/catalogo/{tipo}/{item_id}/reativar")
def catalogo_reativar(tipo:str,item_id:int,request:Request,db:Session=Depends(get_db)):
    require_user(request,db)
    if tipo not in ("insumo","modelo"): raise HTTPException(400,"Tipo inválido")
    item=db.get(Insumo if tipo=="insumo" else ModeloBuque,item_id)
    if not item: raise HTTPException(404,"Item não encontrado")
    item.ativo=True; db.commit(); return {"ok":True}

# Recarrega as configurações locais de marca a partir do .env ao iniciar.
