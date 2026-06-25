# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 — Lakehouse + Triagem GenAI (To-Do)
# MAGIC
# MAGIC Agora que o OLTP existe (Lab 01), trazemos os chamados para o **lakehouse** e os
# MAGIC enriquecemos com **AI Functions** — sem treinar modelo.
# MAGIC
# MAGIC ```
# MAGIC read replica (Lakebase no UC) ──CREATE TABLE AS──► bronze_tickets ──GenAI──► gold_tickets_enriched
# MAGIC ```
# MAGIC
# MAGIC | Campo IA | Funcao |
# MAGIC |---|---|
# MAGIC | `categoria_ia` | `ai_classify` |
# MAGIC | `sentimento_ia` | `ai_analyze_sentiment` |
# MAGIC | `urgencia_ia`, `resumo_ia`, `resposta_sugerida_ia` | `ai_query` (Claude, JSON) |

# COMMAND ----------

# MAGIC %md
# MAGIC ## 🔧 O que personalizar neste lab
# MAGIC | Valor | Onde | Sugestao |
# MAGIC |---|---|---|
# MAGIC | **Catalogo da read replica** | Passo 1 (TODO 0) | o que voce registrou no Lab 01 (`<seu_nome>_lakebase`) |
# MAGIC | **Schema** | celula abaixo | ✅ automatico (via `current_user()`) — nao mexer |
# MAGIC
# MAGIC 3 TO-DOs de IA + 1 TO-DO para criar a bronze. Procure por `TODO` e `👉 ALTERE`.
# MAGIC Se travar, veja `02c_triagem_completo`. Ou peca ao **Genie Code** (`02a_genie_code`).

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

# MAGIC %md
# MAGIC ### **TODO 0** — Criar a `bronze_tickets` a partir da read replica do Lakebase
# MAGIC O dado nasceu no OLTP (Lab 01). Aqui ele entra no lakehouse com um `CREATE TABLE AS`.

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 👉 ALTERE: troque <seu_nome>_lakebase pelo catalogo registrado no Lab 01
# MAGIC CREATE OR REPLACE TABLE bronze_tickets AS
# MAGIC SELECT ticket_id, created_at, customer_name, customer_email, customer_id,
# MAGIC        channel, product, subject, description, status, resolution
# MAGIC FROM <seu_nome>_lakebase.public.tickets_raw;

# COMMAND ----------

# MAGIC %md
# MAGIC ### **TO-DO 1** — Classificacao e sentimento
# MAGIC - `ai_classify(description, array(...7 categorias...))`
# MAGIC - `ai_analyze_sentiment(description)` (retorna positive/negative/neutral/mixed)
# MAGIC
# MAGIC > Categorias: Faturamento, Entrega, Produto/Servico, Cancelamento, Acesso/Conta, Reembolso, Elogio/Duvida

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE gold_tickets_enriched AS
# MAGIC WITH ai AS (
# MAGIC   SELECT
# MAGIC     t.*,
# MAGIC     -- TODO 1a: classifique a 'description' nas 7 categorias
# MAGIC     ____________________________________ AS categoria_ia,
# MAGIC     -- TODO 1b: analise o sentimento (traduzido p/ pt-BR no CASE abaixo)
# MAGIC     CASE ____________________________________
# MAGIC       WHEN 'positive' THEN 'positivo' WHEN 'negative' THEN 'negativo'
# MAGIC       WHEN 'neutral'  THEN 'neutro'   ELSE 'misto' END AS sentimento_ia,
# MAGIC     -- TODO 2: ai_query (Claude 'databricks-claude-haiku-4-5') retornando JSON com
# MAGIC     --   "urgencia" (alta so p/ servico fora do ar/sem acesso, valor>R$500, tom juridico
# MAGIC     --   ou cancelamento; baixa p/ duvidas/elogios; senao media), "resumo", "resposta_sugerida".
# MAGIC     --   Extraia o JSON com regexp_extract(..., '(?s)\\{.*\\}', 0).
# MAGIC     ____________________________________ AS ia_json
# MAGIC   FROM bronze_tickets t
# MAGIC ),
# MAGIC parsed AS (
# MAGIC   -- TODO 3: from_json(ia_json, 'STRUCT<urgencia:STRING, resumo:STRING, resposta_sugerida:STRING>')
# MAGIC   SELECT *, ____________________________________ AS j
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
# MAGIC -- Chave primaria (necessaria para a synced table do app, no fechamento do loop)
# MAGIC ALTER TABLE gold_tickets_enriched ALTER COLUMN ticket_id SET NOT NULL;
# MAGIC ALTER TABLE gold_tickets_enriched ADD CONSTRAINT pk_gold_tickets PRIMARY KEY (ticket_id);

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT categoria_ia, sentimento_ia, urgencia_ia, count(*) qtd
# MAGIC FROM gold_tickets_enriched GROUP BY ALL ORDER BY qtd DESC;

# COMMAND ----------

# MAGIC %md
# MAGIC ✅ Gold enriquecido. Proximo: **`03_Lab_VectorSearch`** (similares + RAG).
