# Atelier de Buquês

Aplicação web responsiva para agenda de encomendas, lista de compras e orçamento rápido. Usa FastAPI, SQLAlchemy 2, SQLite local e aceita PostgreSQL via `DATABASE_URL`.

## Rodar localmente

Requer Python 3.11 ou superior.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copie `.env.example` para `.env` e ajuste `ADMIN_EMAIL`, `ADMIN_PASSWORD` e `SECRET_KEY`. A configuração é lida do ambiente; para carregar o arquivo `.env`, instale `python-dotenv` ou exporte as variáveis antes de iniciar.

```bash
uvicorn main:app --reload
```

No primeiro início, o banco `buques.db`, o usuário administrador, nove insumos e seis modelos do cardápio são criados automaticamente. Entre com as credenciais configuradas no ambiente.

## PostgreSQL e publicação

Configure `DATABASE_URL` com uma URL PostgreSQL compatível com psycopg, por exemplo `postgresql+psycopg://usuario:senha@host:5432/banco`. No Render, crie um Web Service Python, use `pip install -r requirements.txt` como build command e `uvicorn main:app --host 0.0.0.0 --port $PORT` como start command. Configure as variáveis de ambiente, use um banco PostgreSQL gerenciado (por exemplo Supabase) e defina uma `SECRET_KEY` longa e aleatória. Para cookies seguros em produção, habilite HTTPS e ajuste `https_only=True` no middleware de sessão.

## Funcionalidades

- Login por sessão assinada e senha com bcrypt.
- Agenda com filtros, dados financeiros, entrega, quitação e exclusão.
- Pedidos com itens de catálogo ou montagem personalizada e explosão congelada de insumos.
- Lista de compras agrupada, filtros por evento/período e checklist local.
- Simulador de orçamento, cadastro de eventos, modelos e insumos.
- Manifest e service worker para instalação como PWA.

## Abrir no celular na mesma rede Wi-Fi

Para testar no celular ou tablet conectado ao mesmo Wi-Fi do computador, inicie a aplicação com:

```powershell
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Descubra o IPv4 local do computador com `ipconfig` e abra `http://IP-DO-COMPUTADOR:8000` no outro dispositivo. O endereço `127.0.0.1` sempre aponta para o próprio aparelho, então no celular ele não aponta para o computador. Para acessar de fora da rede local, publique o app em um servidor com HTTPS.

## Publicar com link próprio

O arquivo `render.yaml` deixa pré-configurado um serviço Render chamado `agentaflore`. Para publicar, envie o projeto a um repositório Git e conecte esse repositório ao Render usando o Blueprint. O serviço gratuito poderá receber um endereço `agentaflore.onrender.com` se o nome estiver disponível.

Antes de publicar, configure `DATABASE_URL` com um PostgreSQL persistente (por exemplo, Supabase) e defina `ADMIN_EMAIL` e `ADMIN_PASSWORD` no painel do Render. O Blueprint gera `SECRET_KEY` e ativa cookies seguros para HTTPS. Não use o SQLite local em uma instância gratuita: o disco do serviço pode ser apagado quando reinicia ou suspende.
