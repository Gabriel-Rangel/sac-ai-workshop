# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 01 — Lakebase (OLTP) primeiro
# MAGIC ## Onde os chamados nascem
# MAGIC
# MAGIC O **Lakebase** e o Postgres gerenciado do Databricks: o banco **transacional (OLTP)** do
# MAGIC app de atendimento. Neste lab voce **cria** a instancia, **popula** os chamados direto no
# MAGIC Postgres e **expoe** esse OLTP no Unity Catalog como uma **read replica** (somente leitura).
# MAGIC Só no Lab 02 criaremos a tabela do lakehouse — a partir daqui.
# MAGIC
# MAGIC ```
# MAGIC (Lab 01)  Lakebase <seu_nome>.tickets_raw  ──registrar no UC──►  read replica (read-only)
# MAGIC (Lab 02)  read replica  ──CREATE TABLE AS──►  bronze_tickets (lakehouse)
# MAGIC ```

# COMMAND ----------

# MAGIC %md
# MAGIC ## 🔧 O que personalizar neste lab
# MAGIC | Valor | Onde | Sugestao |
# MAGIC |---|---|---|
# MAGIC | **Nome da instancia Lakebase** | Passo 1 (UI) | `lakebase-<seu_nome>` |
# MAGIC | **Nome do catalogo no UC** | Passo 3 (UI) + Passo 4 (codigo) | `<seu_nome>_lakebase` |
# MAGIC
# MAGIC Procure por **`👉 ALTERE`** nas celulas. O resto pode rodar como esta.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 1 (UI) — Criar a instancia Lakebase
# MAGIC 1. Menu lateral > **Compute** > aba **Database instances** (ou busque "Lakebase").
# MAGIC 2. **Create database instance**.
# MAGIC 3. **Name** = `lakebase-<seu_nome>`  &nbsp; 👉 **ALTERE** (ex.: `lakebase-gabriel_rangel`)
# MAGIC 4. **Create** e aguarde o status **Available** (alguns minutos).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 2 — Criar e POPULAR `tickets_raw` (direto no Postgres)
# MAGIC O dado nasce no OLTP. Vamos gerar ~100 chamados pt-BR no proprio Postgres.
# MAGIC 1. Abra a instancia > **New query** (editor SQL do Postgres da instancia).
# MAGIC 2. Cole **todo** o conteudo de [`populate_tickets_raw.sql`](./populate_tickets_raw.sql)
# MAGIC    (nesta mesma pasta) e **Run**.
# MAGIC 3. A ultima query mostra a contagem por status (deve somar **100**).
# MAGIC
# MAGIC > Esse script cria a tabela `tickets_raw` e a popula — sem depender do lakehouse.
# MAGIC > Em producao, quem insere e o **app** (e o Lakeflow Connect / Zerobus para outras fontes).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 3 (UI) — Registrar o Lakebase no Unity Catalog (read replica)
# MAGIC Isso expoe o OLTP no UC como catalogo **somente-leitura** — **sem job de sync**.
# MAGIC 1. **Catalog** (Catalog Explorer) > **Create** > **Catalog**.
# MAGIC 2. **Type** = **(Lakebase) Database** > selecione `lakebase-<seu_nome>` > database `databricks_postgres`.
# MAGIC 3. **Catalog name** = `<seu_nome>_lakebase`  &nbsp; 👉 **ALTERE**
# MAGIC 4. **Create**.
# MAGIC
# MAGIC > É a "**read replica do OLTP no Unity Catalog**": dá para consultar, com governanca UC,
# MAGIC > os dados transacionais frescos — sem copiar nada.
# MAGIC > Doc: https://docs.databricks.com/aws/en/oltp/projects/register-uc

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 4 — Ler a read replica pelo Unity Catalog
# MAGIC Confirme que o OLTP esta visivel no UC (selecione o SEU SQL Warehouse UC, serverless).

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 👉 ALTERE: troque <seu_nome>_lakebase pelo catalogo que voce registrou no Passo 3
# MAGIC SELECT count(*) AS chamados_no_oltp,
# MAGIC        count(*) FILTER (WHERE status = 'aberto') AS abertos
# MAGIC FROM <seu_nome>_lakebase.<seu_nome>.tickets_raw;

# COMMAND ----------

# MAGIC %md
# MAGIC ✅ OLTP criado, populado e visivel no UC (read replica). Proximo: **`02_Lab_GenAI`** —
# MAGIC criar a tabela do lakehouse **a partir** desta read replica e enriquecer com GenAI.
