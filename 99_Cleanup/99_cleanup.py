# Databricks notebook source
# MAGIC %md
# MAGIC # Workshop — Cleanup
# MAGIC ## Limpeza do Ambiente
# MAGIC
# MAGIC > **ATENCAO:** apaga **permanentemente** todas as tabelas do **seu schema**.
# MAGIC > O backend de referencia (`sac_*`) e a instancia/app compartilhados NAO sao afetados.
# MAGIC
# MAGIC ---

# COMMAND ----------

usuario = spark.sql("SELECT current_user()").collect()[0][0]
nome = usuario.split("@")[0].replace(".", "_").replace("-", "_").lower()
CATALOGO = "workshop_databricks"
SCHEMA = nome
print(f"Limpeza do schema: {CATALOGO}.{SCHEMA}")

# COMMAND ----------

# MAGIC %md ### Remover seu schema completo (CASCADE)

# COMMAND ----------

spark.sql(f"DROP SCHEMA IF EXISTS {CATALOGO}.{SCHEMA} CASCADE")
print(f"Schema {CATALOGO}.{SCHEMA} removido!")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Limpeza manual (UI), se voce criou recursos proprios
# MAGIC 1. **Vector Search**: Compute > Vector Search > seu endpoint/indices > **Delete**
# MAGIC 2. **Lakebase**: Compute > Database instances > sua instancia > **Delete**
# MAGIC 3. **App**: Compute > Apps > `sac-copilot` > **Delete**
# MAGIC 4. **Dashboard / Genie**: mover para a lixeira
# MAGIC
# MAGIC ---
# MAGIC **Ambiente limpo!** Obrigado por participar.
