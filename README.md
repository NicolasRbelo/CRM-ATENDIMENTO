# CRM-ATENDIMENTO

Sistema de atendimento via WhatsApp para um escritório de contabilidade. Um bot
faz a triagem inicial (identifica a empresa, pergunta o setor, responde FAQs) e
encaminha cada contato para a fila do setor/analista correto; os atendentes
respondem pelo painel web em tempo real.

## Stack

- **Backend**: Python 3.12, FastAPI + python-socketio, SQLAlchemy 2 + Alembic, Redis + RQ
- **Banco de dados**: Supabase (Postgres)
- **WhatsApp**: Evolution API (self-hosted, Baileys)
- **Mídia**: Supabase Storage (S3-compatible)
- **Frontend**: React 19 + Vite + TypeScript, socket.io-client

## Rodando localmente

```bash
cp .env.example .env   # preencha com valores reais (Supabase, segredos, etc)
docker compose up -d --build
```

Backend sobe em `http://localhost:5000`. Para o painel:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

## Testes (backend)

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt -r requirements-dev.txt
.venv/Scripts/python -m pytest -q
```

## Deploy de demonstração

- **Backend** ([render.yaml](render.yaml)): só o serviço web (sem worker nem
  Evolution API/Postgres interno — um ambiente público de demonstração não
  pode expor um número de WhatsApp real). Importe este repositório como
  Blueprint no [Render](https://render.com) e preencha `DATABASE_URL` (Supabase)
  nas variáveis de ambiente marcadas como manuais.
- **Frontend** ([frontend/vercel.json](frontend/vercel.json)): importe a pasta
  `frontend/` como projeto na [Vercel](https://vercel.com) e defina
  `VITE_API_URL` apontando para a URL do backend no Render.

Esse deploy mostra o painel funcionando (login, fila, FAQs, dados de exemplo);
o fluxo completo com WhatsApp real precisa do `docker-compose.yml` local.

## Estrutura

```
backend/   API (FastAPI), bot, jobs, modelos, migrations, testes
frontend/  Painel web (React + Vite)
docs/      Notas de integração com a Evolution API
```
