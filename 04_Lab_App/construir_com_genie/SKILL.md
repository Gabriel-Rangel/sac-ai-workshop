---
name: sac-app-builder
description: Como construir um Databricks App (FastAPI) que le/grava no Lakebase (Postgres OLTP), consulta Vector Search e chama um LLM (ai_query/serving). Use quando o usuario pedir para criar/reconstruir o app de atendimento (SAC Copilot) ou um app Databricks que conecta Lakebase + Vector Search + Model Serving.
---

# Construir um Databricks App (FastAPI) com Lakebase + Vector Search + LLM

Padrao para um app **FastAPI** servido por **Databricks Apps**, que:
- **le** chamados enriquecidos de uma **synced table no Lakebase** (baixa latencia);
- **grava** novos chamados na tabela OLTP do Lakebase;
- usa **Vector Search** para "chamados similares" e **RAG** sobre a base de conhecimento;
- chama um **LLM** (serving endpoint) para a resposta do RAG.

> ⚠️ Nada de nomes fixos. Tudo vem de **variaveis de ambiente** (`app.yaml`) e o schema do
> usuario vem de `current_user()`. Cada participante roda no SEU workspace/schema/Lakebase.

## Estrutura de arquivos
```
app/
  app.yaml            # command (uvicorn) + env (recursos, configuravel pelo participante)
  requirements.txt    # fastapi, uvicorn[standard], psycopg2-binary, databricks-sdk, requests
  main.py             # rotas FastAPI + serve o static/
  db.py               # conexao Lakebase (Postgres)
  ai.py               # Vector Search + LLM via REST
  static/index.html   # UI (single page; Tailwind via CDN + JS puro e suficiente)
```

## app.yaml (env configuravel — o participante troca <seu_usuario>)
```yaml
command: ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
env:
  - {name: LAKEBASE_INSTANCE, value: "lakebase-<seu_usuario>"}
  - {name: PGDATABASE,        value: "databricks_postgres"}
  - {name: OLTP_TABLE,        value: "<seu_usuario>.tickets_raw"}    # app GRAVA aqui
  - {name: SERVING_TABLE,     value: "<seu_usuario>.tickets_enriched"}  # synced table; app LE aqui
  - {name: VS_ENDPOINT,       value: "sac_ai_<seu_usuario>"}
  - {name: KB_INDEX,          value: "workshop_databricks.<seu_usuario>.kb_index"}
  - {name: TICKET_INDEX,      value: "workshop_databricks.<seu_usuario>.ticket_index"}
  - {name: LLM_ENDPOINT,      value: "databricks-claude-haiku-4-5"}
```

## db.py — conectar no Lakebase (PADRAO CRITICO)
O resource **Database** injeta `PGHOST/PGPORT/PGUSER/PGDATABASE`, mas no **Lakebase autoscale
NAO injeta `PGPASSWORD`**, e a REST `/api/2.0/database/credentials` (estilo provisioned, com
`instance_names`) retorna **400**. Solucao: usar o **token OAuth do service principal como senha**.
```python
import os, psycopg2
from psycopg2.extras import RealDictCursor
from databricks.sdk.core import Config
_cfg = Config()

def _bearer():
    return _cfg.authenticate()["Authorization"].split(" ", 1)[1]  # token OAuth do SP = senha PG

def get_conn():
    return psycopg2.connect(
        host=os.environ["PGHOST"], port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "databricks_postgres"),
        user=os.getenv("PGUSER") or os.getenv("DATABRICKS_CLIENT_ID"),
        password=os.getenv("PGPASSWORD") or _bearer(),
        sslmode="require", cursor_factory=RealDictCursor, connect_timeout=10)
```

## ai.py — Vector Search + LLM via REST (sem dependencias extras)
```python
import os, requests
from databricks.sdk.core import Config
_cfg = Config()
_BASE = _cfg.host.rstrip("/")                 # ⚠️ Config().host JA inclui https:// — nao prefixe
def _h(): h=_cfg.authenticate(); h["Content-Type"]="application/json"; return h

def vs_search(index, q, columns, n=5):
    r = requests.post(f"{_BASE}/api/2.0/vector-search/indexes/{index}/query",
                      headers=_h(), json={"columns": columns, "query_text": q, "num_results": n}, timeout=30)
    r.raise_for_status(); d = r.json()
    cols = [c["name"] for c in d["manifest"]["columns"]]
    return [dict(zip(cols, row)) for row in d.get("result", {}).get("data_array", [])]

def chat(messages, max_tokens=400):
    r = requests.post(f"{_BASE}/serving-endpoints/{os.environ['LLM_ENDPOINT']}/invocations",
                      headers=_h(), json={"messages": messages, "max_tokens": max_tokens}, timeout=60)
    r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]
```
- **RAG**: `vs_search(KB_INDEX, pergunta, ["title","content"])` -> monta contexto -> `chat([...])` citando a fonte.
- **Similares**: `vs_search(TICKET_INDEX, descricao_do_chamado, ["ticket_id","subject","description","resolution"])`.

## main.py — rotas (le SERVING_TABLE/OLTP_TABLE do env)
- `GET /api/stats` — contagens (total, abertos, urgentes, pendentes).
- `GET /api/tickets?status=&q=` — lista da `SERVING_TABLE`.
- `GET /api/tickets/{id}` — detalhe.
- `POST /api/tickets` — INSERT na `OLTP_TABLE` (novo chamado, status 'aberto').
- `GET /api/tickets/{id}/similar` — Vector Search no TICKET_INDEX.
- `POST /api/kb/ask` — RAG (KB_INDEX + LLM).
- `GET /` — serve `static/index.html`.

## Deploy (Databricks Apps)
1. **Create app** (UI ou `databricks apps create`).
2. **Resources**: Database (`Can connect and create`), Serving endpoint (`Can query`),
   **2x AI Search index** (`Can select`) — o resource AI Search index ja concede o SELECT (dispensa GRANT UC).
3. **User authorization**: deixar VAZIO (app roda como service principal, nao on-behalf-of-user).
4. **Grants no Postgres** (o resource Database so da CONEXAO): no SQL editor da instancia, como dono:
   ```sql
   GRANT USAGE ON SCHEMA "<schema>" TO "<sp_client_id>";
   GRANT SELECT ON "<schema>".tickets_enriched TO "<sp_client_id>";
   GRANT SELECT, INSERT, UPDATE ON "<schema>".tickets_raw TO "<sp_client_id>";
   ALTER DEFAULT PRIVILEGES IN SCHEMA "<schema>" GRANT SELECT, INSERT, UPDATE ON TABLES TO "<sp_client_id>";
   ```
   `<sp_client_id>` = `service_principal_client_id` do app (= PGUSER). Role membership NAO e permitido.
5. (Opcional) **App telemetry**: exporta OTEL (metricas/logs/traces) para um schema do UC.

## Armadilhas (sempre lembrar)
- Lakebase autoscale NAO injeta PGPASSWORD -> use token OAuth do SP como senha (acima).
- `Config().host` ja tem `https://` -> nao prefixe de novo.
- Runtime do Apps pode ter `databricks-sdk` antigo (sem `w.database`) -> use REST.
- `psycopg2-binary` PRECISA estar no requirements.txt.
- Console abriu vazio -> quase sempre faltam os GRANTs no Postgres.
- Mantenha a tabela fonte estavel (MERGE, nao CREATE OR REPLACE) se uma synced table le dela.
