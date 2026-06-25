# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 — Lakehouse + Triagem GenAI (Completo / gabarito)
# MAGIC `read replica (Lakebase) -> bronze_tickets -> gold_tickets_enriched` com AI Functions.
# MAGIC Schema detectado automaticamente. Troque `<seu_usuario>_lakebase` pelo catalogo que voce registrou no Lab 01.

# COMMAND ----------

usuario = spark.sql("SELECT current_user()").collect()[0][0]
nome = usuario.split("@")[0].replace(".", "_").replace("-", "_").lower()
CATALOGO = "workshop_databricks"
SCHEMA = nome
spark.sql(f"USE CATALOG {CATALOGO}")
spark.sql(f"USE SCHEMA {SCHEMA}")
print(f"Ambiente: {CATALOGO}.{SCHEMA}")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- Bronze a partir da read replica do Lakebase (👉 troque <seu_usuario>_lakebase pelo seu catalogo do Lab 01)
# MAGIC CREATE OR REPLACE TABLE bronze_tickets AS
# MAGIC SELECT ticket_id, created_at, customer_name, customer_email, customer_id,
# MAGIC        channel, product, subject, description, status, resolution
# MAGIC FROM <seu_usuario>_lakebase.public.tickets_raw;

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE gold_tickets_enriched AS
# MAGIC WITH ai AS (
# MAGIC   SELECT
# MAGIC     t.*,
# MAGIC     ai_classify(description, array('Faturamento','Entrega','Produto/Servico',
# MAGIC         'Cancelamento','Acesso/Conta','Reembolso','Elogio/Duvida')) AS categoria_ia,
# MAGIC     CASE ai_analyze_sentiment(description)
# MAGIC       WHEN 'positive' THEN 'positivo' WHEN 'negative' THEN 'negativo'
# MAGIC       WHEN 'neutral'  THEN 'neutro'   ELSE 'misto' END AS sentimento_ia,
# MAGIC     regexp_extract(
# MAGIC       ai_query(
# MAGIC         'databricks-claude-haiku-4-5',
# MAGIC         concat('Voce e um analista de SAC. Leia o chamado e responda APENAS um JSON valido com as chaves ',
# MAGIC                '"urgencia", "resumo" e "resposta_sugerida". ',
# MAGIC                'Regra de urgencia: use "alta" SOMENTE se houver servico fora do ar/sem acesso, ',
# MAGIC                'valor acima de R$500, tom juridico/ameaca de processo, ou pedido explicito de cancelamento; ',
# MAGIC                'use "baixa" para duvidas, elogios e pedidos simples de informacao; ',
# MAGIC                'use "media" para os demais casos. Seja criterioso e varie entre baixa/media/alta. ',
# MAGIC                '"resumo" = 1 frase curta em pt-BR. ',
# MAGIC                '"resposta_sugerida" = resposta cordial e objetiva ao cliente em pt-BR, 2-3 frases. ',
# MAGIC                'Chamado: ', description)
# MAGIC       ), '(?s)\\{.*\\}', 0) AS ia_json
# MAGIC   FROM bronze_tickets t
# MAGIC ),
# MAGIC parsed AS (
# MAGIC   SELECT *, from_json(ia_json,
# MAGIC       'STRUCT<urgencia:STRING, resumo:STRING, resposta_sugerida:STRING>') AS j
# MAGIC   FROM ai
# MAGIC )
# MAGIC SELECT
# MAGIC   ticket_id, created_at, customer_name, customer_email, customer_id, channel, product,
# MAGIC   subject, description, status, resolution,
# MAGIC   coalesce(categoria_ia,'Outros') AS categoria_ia, sentimento_ia,
# MAGIC   coalesce(j.urgencia,'media') AS urgencia_ia,
# MAGIC   coalesce(j.resumo, subject)  AS resumo_ia,
# MAGIC   j.resposta_sugerida          AS resposta_sugerida_ia
# MAGIC FROM parsed;

# COMMAND ----------

# MAGIC %sql
# MAGIC ALTER TABLE gold_tickets_enriched ALTER COLUMN ticket_id SET NOT NULL;
# MAGIC ALTER TABLE gold_tickets_enriched ADD CONSTRAINT pk_gold_tickets PRIMARY KEY (ticket_id);
# MAGIC ALTER TABLE gold_tickets_enriched SET TBLPROPERTIES (delta.enableChangeDataFeed = true);

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT ticket_id, categoria_ia, sentimento_ia, urgencia_ia, resumo_ia, resposta_sugerida_ia
# MAGIC FROM gold_tickets_enriched WHERE status = 'aberto' LIMIT 5;
