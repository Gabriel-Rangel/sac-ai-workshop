# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 — Triagem GenAI (To-Do)
# MAGIC
# MAGIC Um **unico `ai_query`** le a read replica e gera, num JSON, todos os campos da triagem →
# MAGIC `gold_tickets_enriched`. Sem treinar modelo, sem bronze.
# MAGIC
# MAGIC ⚠️ Usamos `CREATE TABLE IF NOT EXISTS` + **`MERGE`** (incremental) — **nao** `CREATE OR
# MAGIC REPLACE` (recriar a tabela quebraria a synced table do Lab 04: ela faz streaming da fonte).
# MAGIC
# MAGIC ```
# MAGIC read replica (Lakebase no UC) ──ai_query (JSON) + MERGE──► gold_tickets_enriched
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ## 🔧 O que personalizar neste lab
# MAGIC | Valor | Onde | Sugestao |
# MAGIC |---|---|---|
# MAGIC | **Read replica** (catalogo.schema) | TODO 1 (`FROM`) | a do Lab 01 (ex.: `<seu_nome>_lakebase.<seu_nome>`) |
# MAGIC | **Schema** | celula abaixo | ✅ automatico (via `current_user()`) — nao mexer |
# MAGIC
# MAGIC 2 TO-DOs. Se travar, veja `02c_triagem_completo`. Ou peca ao **Genie Code** (`02a_genie_code`).

# COMMAND ----------

# Schema automatico (mesmo do Lab 00)
usuario = spark.sql("SELECT current_user()").collect()[0][0]
nome = usuario.split("@")[0].replace(".", "_").replace("-", "_").lower()
CATALOGO = "workshop_databricks"
SCHEMA = nome
spark.sql(f"USE CATALOG {CATALOGO}")
spark.sql(f"USE SCHEMA {SCHEMA}")
print(f"Ambiente: {CATALOGO}.{SCHEMA}")

# COMMAND ----------

# MAGIC %md ### 1) Tabela estavel (uma vez) — schema fixo + PK + CDF

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE TABLE IF NOT EXISTS gold_tickets_enriched (
# MAGIC   ticket_id STRING NOT NULL,
# MAGIC   created_at TIMESTAMP, customer_name STRING, customer_email STRING, customer_id STRING,
# MAGIC   channel STRING, product STRING, subject STRING, description STRING, status STRING, resolution STRING,
# MAGIC   categoria_ia STRING, sentimento_ia STRING, urgencia_ia STRING, resumo_ia STRING, resposta_sugerida_ia STRING,
# MAGIC   CONSTRAINT pk_gold_tickets PRIMARY KEY (ticket_id)
# MAGIC ) TBLPROPERTIES (delta.enableChangeDataFeed = true);

# COMMAND ----------

# MAGIC %md
# MAGIC ### 2) Triagem incremental (`MERGE`) — `ai_query` so nos chamados novos
# MAGIC **TODO 1:** complete o `ai_query` (modelo `databricks-claude-haiku-4-5`) pedindo um **JSON**
# MAGIC com `categoria`, `sentimento`, `urgencia`, `resumo`, `resposta_sugerida`; envolva com
# MAGIC `regexp_extract(..., '(?s)\\{.*\\}', 0)`.
# MAGIC **TODO 2:** faca o `from_json` para um STRUCT com esses 5 campos.

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO gold_tickets_enriched tgt
# MAGIC USING (
# MAGIC   WITH novos AS (
# MAGIC     -- 👉 ALTERE: read replica do Lab 01 (catalogo.schema.tickets_raw)
# MAGIC     SELECT t.* FROM <seu_nome>_lakebase.<seu_nome>.tickets_raw t
# MAGIC     WHERE t.ticket_id NOT IN (SELECT ticket_id FROM gold_tickets_enriched)
# MAGIC   ),
# MAGIC   ai AS (
# MAGIC     -- TODO 1: ai_query(...) retornando JSON, envolvido por regexp_extract(..., '(?s)\\{.*\\}', 0)
# MAGIC     SELECT n.*, ____________________________________ AS ia_json
# MAGIC     FROM novos n
# MAGIC   ),
# MAGIC   parsed AS (
# MAGIC     -- TODO 2: from_json p/ STRUCT<categoria, sentimento, urgencia, resumo, resposta_sugerida>
# MAGIC     SELECT *, ____________________________________ AS j
# MAGIC     FROM ai
# MAGIC   )
# MAGIC   SELECT
# MAGIC     ticket_id, created_at, customer_name, customer_email, customer_id, channel, product,
# MAGIC     subject, description, status, resolution,
# MAGIC     coalesce(j.categoria,'Outros')  AS categoria_ia,
# MAGIC     coalesce(j.sentimento,'neutro') AS sentimento_ia,
# MAGIC     coalesce(j.urgencia,'media')    AS urgencia_ia,
# MAGIC     coalesce(j.resumo, subject)     AS resumo_ia,
# MAGIC     j.resposta_sugerida             AS resposta_sugerida_ia
# MAGIC   FROM parsed
# MAGIC ) src
# MAGIC ON tgt.ticket_id = src.ticket_id
# MAGIC WHEN NOT MATCHED THEN INSERT *;

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT categoria_ia, sentimento_ia, urgencia_ia, count(*) qtd
# MAGIC FROM gold_tickets_enriched GROUP BY ALL ORDER BY qtd DESC;

# COMMAND ----------

# MAGIC %md
# MAGIC ✅ Gold enriquecido (incremental). Proximo: **`03_Lab_VectorSearch`**.
