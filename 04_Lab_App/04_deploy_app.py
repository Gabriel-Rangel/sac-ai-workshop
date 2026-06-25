# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 04 — Databricks App (deploy guiado)
# MAGIC
# MAGIC App **FastAPI** que torna o loop tangivel: cria chamados no Lakebase (OLTP), le a fila
# MAGIC ja triada pela IA, e oferece **chamados similares** + **perguntar a base** (RAG).
# MAGIC
# MAGIC Arquivos nesta pasta: `main.py` (rotas), `db.py` (Lakebase via REST), `ai.py`
# MAGIC (Vector Search + LLM), `static/index.html` (UI), `app.yaml`, `requirements.txt`.
# MAGIC
# MAGIC > Tudo aponta para os **SEUS** recursos: tabelas em `workshop_databricks.<seu_usuario>`
# MAGIC > e no seu Lakebase `lakebase-<seu_usuario>`.
# MAGIC > **Por que FastAPI e nao APX?** Robusto e legivel p/ um workshop ao vivo (sem build React/bun).
# MAGIC
# MAGIC > ## ⚠️ Console abriu **vazio**? (problema mais comum)
# MAGIC > O resource **Database** so concede **conexao** ao service principal — **nao** privilegio de
# MAGIC > tabela (seguranca padrao do Postgres). Se o app abre sem chamados, quase sempre faltam os
# MAGIC > **GRANTs no Postgres** (secao "Permissoes do service principal" abaixo). Rode-os no SQL
# MAGIC > editor da instancia Lakebase. Inclua o `ALTER DEFAULT PRIVILEGES` para nao perder o acesso
# MAGIC > a cada re-sync (a synced table e recriada).

# COMMAND ----------

# MAGIC %md
# MAGIC ## 🔧 O que personalizar (no `app.yaml`)
# MAGIC Antes do deploy, edite [`app.yaml`](./app.yaml) e troque **`<seu_usuario>`** nas variaveis:
# MAGIC
# MAGIC | Variavel | Valor |
# MAGIC |---|---|
# MAGIC | `LAKEBASE_INSTANCE` | `lakebase-<seu_usuario>` (Lab 01) |
# MAGIC | `OLTP_TABLE` | `public.tickets_raw` (o app grava) |
# MAGIC | `SERVING_TABLE` | `<seu_usuario>.tickets_enriched` (synced table que o app le — Passo 1) |
# MAGIC | `VS_ENDPOINT` | `sac_ai_<seu_usuario>` (Lab 03) |
# MAGIC | `KB_INDEX` / `TICKET_INDEX` | `workshop_databricks.<seu_usuario>.kb_index` / `...ticket_index` |
# MAGIC | `LLM_ENDPOINT` | `databricks-claude-haiku-4-5` |

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 1 (UI) — Synced table: servir o Gold de volta ao Lakebase (reverse ETL)
# MAGIC O app le os chamados enriquecidos **do Lakebase** (baixa latencia). Replicamos
# MAGIC `gold_tickets_enriched` (Delta) para o Postgres com uma **synced table** — o padrao
# MAGIC **Delta → Lakebase** (reverse ETL gerenciado).
# MAGIC
# MAGIC 1. **Catalog Explorer** > abra `workshop_databricks.<seu_usuario>.gold_tickets_enriched`.
# MAGIC 2. Botao **Create** > **Synced table**.
# MAGIC 3. Configure:
# MAGIC    - **Database instance** = `lakebase-<seu_usuario>`  &nbsp; 👉 **ALTERE**
# MAGIC    - **Primary key** = `ticket_id`
# MAGIC    - **Sync mode** = **Snapshot** (carga unica; **Triggered**/**Continuous** p/ refresh)
# MAGIC    - **Destination (UC)** = `workshop_databricks.<seu_usuario>.tickets_enriched`
# MAGIC      → no Postgres aparece como **`<seu_usuario>.tickets_enriched`** (schema PG = schema UC)
# MAGIC 4. **Create** e acompanhe ate **Online**. Esse e o valor de `SERVING_TABLE` no `app.yaml`.
# MAGIC
# MAGIC > **Re-sincronizar** (apos nova triagem): abra a synced table > **Sync now**
# MAGIC > (ou `scripts/run_triagem.py`).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 2 — Opcao A (UI) — criar e publicar o app
# MAGIC 1. Edite o `app.yaml` (quadro acima) com os SEUS valores.
# MAGIC 2. Menu lateral > **Compute** > aba **Apps** > **Create app** > **Custom**.
# MAGIC 3. Name = `sac-copilot-<seu_usuario>`  &nbsp; 👉 **ALTERE**. **Create** (provisiona o app + *service principal*).
# MAGIC 4. **Configure** > **+ Add resource** (adicione os 4):
# MAGIC    - **Database** = `lakebase-<seu_usuario>` (**Can connect and create**)
# MAGIC    - **Serving endpoint** = `databricks-claude-haiku-4-5` (**Can query**)
# MAGIC    - **AI Search index** = `workshop_databricks.<seu_usuario>.kb_index` (**Can select**)
# MAGIC    - **AI Search index** = `workshop_databricks.<seu_usuario>.ticket_index` (**Can select**)
# MAGIC 5. **User authorization (Preview):** deixe **vazio** — o app roda como *service principal*
# MAGIC    (nao acessa nada em nome do usuario). Nao precisa de scopes.
# MAGIC 6. **App telemetry (Preview)** — exporta logs do servidor e, opcionalmente, **metricas, logs
# MAGIC    e traces OTEL** para o Unity Catalog (observabilidade do app):
# MAGIC    - **Unity Catalog location** = `workshop_databricks.<seu_usuario>`  &nbsp; 👉 **ALTERE**
# MAGIC    - **Optional table prefix** = ex.: `sac` (opcional)
# MAGIC    - Cria/append em 3 tabelas: `<prefix>_otel_metrics`, `<prefix>_otel_spans`,
# MAGIC      `<prefix>_otel_logs` (ou `otel_*` sem prefixo). Otimo p/ monitorar latencia/erros do app.
# MAGIC 7. **Compute** > **Instance size** = `Medium` (suficiente p/ o workshop).
# MAGIC 8. **Deploy** apontando para esta pasta no Workspace. Abra a **URL**.
# MAGIC
# MAGIC > 💡 Adicionar os indices como **AI Search index** ja concede `Can select` ao SP —
# MAGIC > **substitui** os GRANTs de Vector Search da secao abaixo.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Opcao B (CLI) — terminal local (profile gabriel-dev)
# MAGIC ```bash
# MAGIC APP=sac-copilot-<seu_usuario>
# MAGIC databricks apps create $APP -p gabriel-dev
# MAGIC databricks apps update $APP --json @resources/app-resources.json -p gabriel-dev
# MAGIC WSPATH=/Workspace/Users/<voce>/sac-ai-workshop/04_Lab_App
# MAGIC databricks workspace import-dir 04_Lab_App "$WSPATH" --overwrite -p gabriel-dev
# MAGIC databricks apps deploy $APP --source-code-path "$WSPATH" -p gabriel-dev
# MAGIC databricks apps get $APP -p gabriel-dev   # pega a URL
# MAGIC ```
# MAGIC > Ajuste `resources/app-resources.json` para `lakebase-<seu_usuario>`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Permissoes do service principal (uma vez)
# MAGIC O `<sp_client_id>` vem de `databricks apps get <app>` (`service_principal_client_id`).
# MAGIC
# MAGIC **Vector Search — (OPCIONAL)** so se voce NAO adicionou os indices como **AI Search index**
# MAGIC no Passo 4 (o resource ja concede `Can select`). Caso contrario, via UC:
# MAGIC ```sql
# MAGIC GRANT USE CATALOG ON CATALOG workshop_databricks TO `<sp_client_id>`;
# MAGIC GRANT USE SCHEMA  ON SCHEMA  workshop_databricks.<seu_usuario> TO `<sp_client_id>`;
# MAGIC GRANT SELECT ON TABLE workshop_databricks.<seu_usuario>.kb_index     TO `<sp_client_id>`;
# MAGIC GRANT SELECT ON TABLE workshop_databricks.<seu_usuario>.ticket_index TO `<sp_client_id>`;
# MAGIC ```
# MAGIC **Lakebase (Postgres) — NECESSARIO** (o resource Database da conexao, mas nao privilegio
# MAGIC de tabela). No SQL editor da instancia, como dono:
# MAGIC ```sql
# MAGIC GRANT USAGE ON SCHEMA public TO "<sp_client_id>";
# MAGIC GRANT SELECT, INSERT, UPDATE ON public.tickets_raw TO "<sp_client_id>";
# MAGIC GRANT USAGE ON SCHEMA "<seu_usuario>" TO "<sp_client_id>";
# MAGIC GRANT SELECT ON "<seu_usuario>".tickets_enriched TO "<sp_client_id>";
# MAGIC -- mantem o acesso a cada re-sync (a synced table e recriada -> novos grants automaticos):
# MAGIC ALTER DEFAULT PRIVILEGES IN SCHEMA "<seu_usuario>" GRANT SELECT ON TABLES TO "<sp_client_id>";
# MAGIC ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE ON TABLES TO "<sp_client_id>";
# MAGIC ```
# MAGIC > `<sp_client_id>` = o valor de **PGUSER** (o role do SP). **Role membership**
# MAGIC > (`GRANT <voce> TO <sp>`) **nao** e permitido no Lakebase — use os GRANTs acima.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Rodar localmente (dev)
# MAGIC ```bash
# MAGIC cd 04_Lab_App
# MAGIC export DATABRICKS_CONFIG_PROFILE=gabriel-dev
# MAGIC # exporte as mesmas variaveis do app.yaml (LAKEBASE_INSTANCE, SERVING_TABLE, VS_ENDPOINT, ...)
# MAGIC python3 -m uvicorn main:app --port 8123
# MAGIC ```
# MAGIC
# MAGIC ## Armadilhas (ja tratadas no codigo)
# MAGIC - **Lakebase autoscale NAO injeta `PGPASSWORD`** (so PGHOST/PGUSER/PGPORT/PGDATABASE) e a
# MAGIC   REST `/api/2.0/database/credentials` (estilo provisioned) da **400**. Solucao no `db.py`:
# MAGIC   usar o **token OAuth do service principal como senha** do Postgres (`Config().authenticate()`).
# MAGIC - Mesmo com o resource Database, o SP precisa de **GRANT** nas tabelas (erro
# MAGIC   `permission denied for schema ...`). Rode os grants da secao acima no SQL editor da instancia.
# MAGIC - `Config().host` ja inclui `https://` → nao prefixe de novo.
# MAGIC - Usuario Postgres do app = `DATABRICKS_CLIENT_ID` (client id do SP).
# MAGIC - `psycopg2-binary` precisa estar no `requirements.txt`.
