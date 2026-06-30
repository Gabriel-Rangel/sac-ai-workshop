# Instruction — Reconstruir o app "SAC Copilot" com Vibe Code (Genie Code)

Use este arquivo como **briefing** para o agente de IA (Genie Code / "vibe code") construir o
app no **seu** workspace. É proposital que **não seja rígido**: cada participante roda em um
workspace/schema/Lakebase diferente — o agente deve **adaptar ao seu ambiente**, não copiar
nomes fixos.

> Pré-requisito: você já fez os Labs 01–03 (Lakebase + read replica, `gold_tickets_enriched`,
> índices de Vector Search). Instale a skill **`sac-app-builder`** (e o AI Dev Kit) no Genie
> Code antes de começar — veja `02a_genie_code`.

## Como usar (no Genie Code, Agent mode)
Cole algo como:
> *"Construa um Databricks App em **FastAPI** seguindo a skill `sac-app-builder` e o
> `instruction.md`. Use o **meu** schema (`current_user()`), a **minha** instância Lakebase e o
> **meu** endpoint de Vector Search. Deixe tudo configurável por `app.yaml` (sem nomes fixos)."*

Deixe o agente gerar `app.yaml`, `main.py`, `db.py`, `ai.py`, `static/index.html`,
`requirements.txt`. Itere com ele ("ajuste X", "adicione a aba Y").

## O que o app faz (objetivo)
Uma **Central de Atendimento Inteligente**: o atendente vê os chamados já triados pela IA,
responde mais rápido com **resposta sugerida**, acha **casos similares** e **pergunta à base de
conhecimento** (RAG) — tudo numa tela.

## Telas (mínimo)
1. **Console** — lista os chamados enriquecidos (badges de categoria/sentimento/urgência),
   com filtro por status e busca; KPIs no topo (total, em aberto, urgentes, aguardando triagem).
2. **Novo chamado** — formulário que **grava** um chamado no Lakebase (OLTP).
3. **Detalhe** — chamado completo + resposta sugerida; **Chamados similares** (Vector Search) e
   **Perguntar à base** (RAG).

## Endpoints (sugestão)
`GET /api/stats` · `GET /api/tickets` · `GET /api/tickets/{id}` · `POST /api/tickets` ·
`GET /api/tickets/{id}/similar` · `POST /api/kb/ask` · `GET /` (serve a UI).

## Fontes de dados (configurável — NÃO hardcode)
Tudo via env no `app.yaml` (ajuste `<seu_usuario>`):
- `LAKEBASE_INSTANCE`, `PGDATABASE`
- `OLTP_TABLE` (onde grava, ex.: `<seu_usuario>.tickets_raw`)
- `SERVING_TABLE` (synced table que lê, ex.: `<seu_usuario>.tickets_enriched`)
- `VS_ENDPOINT`, `KB_INDEX`, `TICKET_INDEX`
- `LLM_ENDPOINT` (ex.: `databricks-claude-haiku-4-5` — pode trocar)

## Conexões (o agente deve seguir a skill `sac-app-builder`)
- **Lakebase**: senha = **token OAuth do service principal** (`Config().authenticate()`), pois o
  autoscale não injeta `PGPASSWORD`. `psycopg2-binary` no requirements.
- **Vector Search** e **LLM**: via REST (`Config().host` já tem `https://`).

## Deploy (resumo — detalhes na skill / `04_deploy_app`)
- Resources do app: **Database**, **Serving endpoint**, **2x AI Search index**.
- **User authorization**: vazio (roda como service principal).
- **Grants no Postgres** ao service principal (senão o console abre vazio) + `ALTER DEFAULT
  PRIVILEGES`.

## Pronto quando (definition of done)
- O app abre, os **KPIs e a lista de chamados** aparecem (lendo a synced table).
- **Criar um chamado** grava no OLTP (aparece em "Aguardando triagem").
- **Similares** e **Perguntar à base** retornam resultados.
- Nada hardcoded: trocar o `app.yaml` aponta o app para outro ambiente.
