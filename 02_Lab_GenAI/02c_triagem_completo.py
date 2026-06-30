# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 — Triagem GenAI (Completo / gabarito)
# MAGIC Um **unico `ai_query`** le a read replica do Lakebase e gera todos os campos da triagem
# MAGIC (categoria, sentimento, urgencia, resumo, resposta) num JSON → `gold_tickets_enriched`.
# MAGIC
# MAGIC ⚠️ **Importante:** usamos `CREATE TABLE IF NOT EXISTS` + **`MERGE`** (incremental), e **nao**
# MAGIC `CREATE OR REPLACE`. Recriar a tabela quebraria a **synced table** (Lab 04), que depende do
# MAGIC Change Data Feed continuo da fonte. Com MERGE, re-rodar so enriquece os chamados **novos**.
# MAGIC
# MAGIC 👉 Ajuste a **read replica** (Lab 01) no `FROM`.

# COMMAND ----------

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
# MAGIC O `LEFT ANTI JOIN`/`NOT IN` garante que o `ai_query` rode **apenas nos chamados ainda nao
# MAGIC enriquecidos** (mais barato e nao quebra a synced table).

# COMMAND ----------

# MAGIC %sql
# MAGIC MERGE INTO gold_tickets_enriched tgt
# MAGIC USING (
# MAGIC   WITH novos AS (
# MAGIC     -- 👉 ALTERE: read replica do Lab 01 (catalogo.schema.tickets_raw)
# MAGIC     SELECT t.* FROM <seu_usuario>_lakebase.<seu_usuario>.tickets_raw t
# MAGIC     WHERE t.ticket_id NOT IN (SELECT ticket_id FROM gold_tickets_enriched)
# MAGIC   ),
# MAGIC   ai AS (
# MAGIC     SELECT n.*,
# MAGIC       regexp_extract(
# MAGIC         ai_query(
# MAGIC           'databricks-claude-haiku-4-5',
# MAGIC           concat('Voce e um analista de SAC. Leia o chamado e responda APENAS um JSON valido com as chaves ',
# MAGIC                  '"categoria", "sentimento", "urgencia", "resumo" e "resposta_sugerida". ',
# MAGIC                  'Regras: "categoria" = exatamente uma entre: Faturamento, Entrega, Produto/Servico, ',
# MAGIC                  'Cancelamento, Acesso/Conta, Reembolso, Elogio/Duvida. ',
# MAGIC                  '"sentimento" = exatamente um entre: positivo, negativo, neutro, misto. ',
# MAGIC                  '"urgencia": use "alta" SOMENTE se houver servico fora do ar/sem acesso, ',
# MAGIC                  'valor acima de R$500, tom juridico/ameaca de processo, ou pedido explicito de cancelamento; ',
# MAGIC                  'use "baixa" para duvidas, elogios e pedidos simples; "media" para os demais. ',
# MAGIC                  '"resumo" = 1 frase curta em pt-BR. ',
# MAGIC                  '"resposta_sugerida" = resposta cordial e objetiva ao cliente em pt-BR, 2-3 frases. ',
# MAGIC                  'Chamado: ', description)
# MAGIC         ), '(?s)\\{.*\\}', 0) AS ia_json
# MAGIC     FROM novos n
# MAGIC   ),
# MAGIC   parsed AS (
# MAGIC     SELECT *, from_json(ia_json,
# MAGIC       'STRUCT<categoria:STRING, sentimento:STRING, urgencia:STRING, resumo:STRING, resposta_sugerida:STRING>') AS j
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
