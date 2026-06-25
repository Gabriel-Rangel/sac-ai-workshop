# Databricks notebook source
# MAGIC %md
# MAGIC # Workshop Hands-On Databricks — Central de Atendimento Inteligente
# MAGIC ## Notebook 00 — Configuracao do Ambiente
# MAGIC
# MAGIC **Objetivo:** Configurar o ambiente isolado de cada participante no Unity Catalog.
# MAGIC
# MAGIC O schema de cada participante e criado automaticamente a partir do seu **usuario
# MAGIC Databricks**, sem necessidade de digitar nada.
# MAGIC
# MAGIC ---

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 1: Identificar o participante automaticamente

# COMMAND ----------

# Extrair nome do usuario a partir do email (antes do @)
# Ex: gabriel.rangel@databricks.com -> gabriel_rangel
usuario = spark.sql("SELECT current_user()").collect()[0][0]
nome = usuario.split("@")[0].replace(".", "_").replace("-", "_").lower()

print(f"Usuario: {usuario}")
print(f"Nome derivado: {nome}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Passo 2: Catalogo (compartilhado) + seu Schema isolado
# MAGIC
# MAGIC ```
# MAGIC workshop_databricks                 <-- Catalogo (compartilhado por todos)
# MAGIC   ├── gabriel_rangel                <-- Schema derivado do email (SEU espaco)
# MAGIC   │     ├── bronze_tickets          <-- chamados crus (origem)
# MAGIC   │     ├── gold_tickets_enriched   <-- chamados + triagem GenAI
# MAGIC   │     └── kb_articles             <-- base de conhecimento (KB)
# MAGIC   ├── maria_silva
# MAGIC   └── ...
# MAGIC ```
# MAGIC
# MAGIC > Tudo o que voce construir fica no SEU espaco: tabelas em
# MAGIC > `workshop_databricks.<seu_usuario>` e no seu Lakebase `lakebase-<seu_usuario>`.
# MAGIC > Sem schemas compartilhados.

# COMMAND ----------

CATALOGO = "workshop_databricks"
SCHEMA = nome

spark.sql(f"USE CATALOG {CATALOGO}")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {CATALOGO}.{SCHEMA}")
spark.sql(f"USE SCHEMA {SCHEMA}")

print(f"Catalogo: {CATALOGO} (compartilhado)")
print(f"Schema:   {SCHEMA} (seu espaco isolado)")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Verificacao

# COMMAND ----------

print(f"{'='*60}")
print(f"  AMBIENTE CONFIGURADO COM SUCESSO!")
print(f"{'='*60}")
print(f"  Usuario:   {usuario}")
print(f"  Catalogo:  {CATALOGO}")
print(f"  Schema:    {SCHEMA}")
print(f"{'='*60}")
print()
print("Proximo passo: 01_Lab_Lakebase (criar o OLTP no Lakebase)")
