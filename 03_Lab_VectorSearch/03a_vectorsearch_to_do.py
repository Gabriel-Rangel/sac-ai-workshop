# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 03 — Vector Search (To-Do, guiado por UI)
# MAGIC
# MAGIC **Objetivo:** busca semantica para (a) **RAG** sobre a base de conhecimento e
# MAGIC (b) **chamados similares**. Embeddings gerenciados (`databricks-gte-large-en`).
# MAGIC
# MAGIC ### 2 TO-DOs. Dica: `03b_vectorsearch_completo`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 🔧 O que personalizar neste lab
# MAGIC | Valor | Onde | Sugestao |
# MAGIC |---|---|---|
# MAGIC | **Nome do endpoint** | Passo 2 (UI) + Passo 4 (codigo) | `sac_ai_<seu_usuario>` (ex.: `sac_ai_gabriel_rangel`) |
# MAGIC | **Schema** | celula abaixo | ✅ automatico (via `current_user()`) |

# COMMAND ----------

usuario = spark.sql("SELECT current_user()").collect()[0][0]
nome = usuario.split("@")[0].replace(".", "_").replace("-", "_").lower()
CATALOGO, SCHEMA = "workshop_databricks", nome
ENDPOINT = f"sac_ai_{nome}"   # 👉 ALTERE se quiser outro nome de endpoint
spark.sql(f"USE CATALOG {CATALOGO}"); spark.sql(f"USE SCHEMA {SCHEMA}")
print(f"Schema: {CATALOGO}.{SCHEMA} | Endpoint sugerido: {ENDPOINT}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 0 — Criar a base de conhecimento (KB)
# MAGIC A KB (politicas/FAQ) so e usada aqui, no RAG. Entao criamos agora, logo antes de vetorizar.

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE kb_articles AS
# MAGIC SELECT * FROM VALUES
# MAGIC  ('KB-001','Politica de Reembolso','Reembolso','Reembolsos sao processados em ate 7 dias uteis apos aprovacao. Compras canceladas em ate 7 dias (direito de arrependimento) tem estorno integral. Cobrancas indevidas confirmadas sao estornadas em ate 2 dias uteis, no mesmo meio de pagamento.'),
# MAGIC  ('KB-002','Prazos e Politica de Entrega','Entrega','Prazo padrao: 5 dias uteis em capitais e 8 dias uteis no interior. Atrasos acima de 48h dao direito a reenvio prioritario sem custo. O rastreamento e atualizado a cada etapa por e-mail e SMS.'),
# MAGIC  ('KB-003','Cancelamento de Servicos','Cancelamento','O cliente pode cancelar a qualquer momento pelo app, site ou central. Sem multa para planos sem fidelidade; com fidelidade a multa e proporcional. Confirmacao por e-mail em ate 24h.'),
# MAGIC  ('KB-004','Recuperacao de Acesso e Senha','Acesso/Conta','Para redefinir a senha use Esqueci minha senha na tela de login. O link chega por e-mail em ate 5 minutos (verifique o spam). Contas bloqueadas sao liberadas em 30 minutos ou na hora pela central.'),
# MAGIC  ('KB-005','Contestacao de Cobranca na Fatura','Faturamento','Cobrancas nao reconhecidas podem ser contestadas em ate 90 dias. A analise leva ate 5 dias uteis. Se confirmada a cobranca indevida, o valor e estornado e juros removidos. Guarde o protocolo.'),
# MAGIC  ('KB-006','Suporte Tecnico - Internet','Produto/Servico','Para instabilidade: reinicie o roteador por 30s, verifique cabos e teste em outro dispositivo. Quedas recorrentes geram chamado tecnico com visita em ate 48h. Interrupcoes de area geram abatimento.'),
# MAGIC  ('KB-007','Garantia de Produtos','Produto/Servico','Produtos tem garantia legal de 90 dias mais a do fabricante. Defeitos de fabricacao dao direito a troca ou reparo. A coleta do produto com defeito e gratuita. Prazo de troca: ate 7 dias uteis.'),
# MAGIC  ('KB-008','Programa de Pontos e Fidelidade','Elogio/Duvida','A cada R$ 1 em compras voce acumula 1 ponto. Pontos podem ser trocados por descontos e produtos no catalogo. Pontos expiram em 12 meses. Saldo consultado no app na aba Fidelidade.'),
# MAGIC  ('KB-009','Upgrade e Mudanca de Plano','Elogio/Duvida','O upgrade e imediato e cobrado proporcionalmente no ciclo atual. O downgrade vale a partir do proximo ciclo. Mudancas pelo app sem custo de adesao.'),
# MAGIC  ('KB-010','Cobranca Duplicada','Faturamento','Em cobranca duplicada, o valor extra e estornado integralmente em ate 2 dias uteis apos a confirmacao. Nao e necessario pagar a segunda cobranca. Registre o protocolo.'),
# MAGIC  ('KB-011','Tom de Voz no Atendimento','Interno','Cumprimente pelo nome, demonstre empatia, confirme o problema, apresente a solucao com prazos claros e finalize verificando se ajudou. Para clientes irritados, acolha antes de resolver.'),
# MAGIC  ('KB-012','Escalonamento e Prioridades','Interno','Cobranca indevida acima de R$ 500, falhas de servico acima de 24h ou clientes em tom juridico sao ALTA urgencia. Reclamacoes em redes sociais / Reclame Aqui sao escaladas em ate 2h.')
# MAGIC  AS t(article_id, title, category, content);

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 1 — Habilitar Change Data Feed (necessario p/ Delta Sync)
# MAGIC O indice Delta Sync precisa de **CDF** nas tabelas fonte para acompanhar mudancas.

# COMMAND ----------

# MAGIC %sql
# MAGIC -- TODO 1: complete o TBLPROPERTIES para habilitar Change Data Feed nas duas fontes
# MAGIC ALTER TABLE kb_articles SET TBLPROPERTIES (____________________);          -- TODO
# MAGIC ALTER TABLE gold_tickets_enriched SET TBLPROPERTIES (____________________); -- TODO

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 2 (UI) — Criar o endpoint de Vector Search
# MAGIC 1. Menu lateral > **Compute** > aba **Vector Search**.
# MAGIC 2. **Create** > **Name** = `sac_ai_<seu_usuario>`  &nbsp; 👉 **ALTERE** (ex.: `sac_ai_gabriel_rangel`)
# MAGIC 3. **Type** = **Standard** > **Confirm**. Aguarde ficar **Online**.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 3 (UI) — Criar os indices
# MAGIC No **Catalog Explorer**, abra a tabela > **Create** > **Vector search index**:
# MAGIC
# MAGIC | Indice | Tabela fonte | Coluna p/ embedding | PK | Endpoint | Embedding model |
# MAGIC |---|---|---|---|---|---|
# MAGIC | `kb_index` | `kb_articles` | `content` | `article_id` | `sac_ai_<seu_usuario>` | `databricks-gte-large-en` |
# MAGIC | `ticket_index` | `gold_tickets_enriched` | `description` | `ticket_id` | `sac_ai_<seu_usuario>` | `databricks-gte-large-en` |
# MAGIC
# MAGIC Sync mode = **Triggered**. Aguarde os indices ficarem **Ready**.

# COMMAND ----------

# MAGIC %md ## Passo 4 — Testar a busca (RAG)

# COMMAND ----------

# TODO 2: defina o numero de resultados (num_results) na busca semantica
from databricks.vector_search.client import VectorSearchClient
vsc = VectorSearchClient()
idx = vsc.get_index(ENDPOINT, f"{CATALOGO}.{SCHEMA}.kb_index")
res = idx.similarity_search(
    query_text="qual o prazo de reembolso?",
    columns=["title", "content"],
    num_results=____)   # TODO
print(res)

# COMMAND ----------

# MAGIC %md
# MAGIC O **app** (Lab 04) consome **os dois indices** via REST (`ai.py`): `ticket_index` para
# MAGIC "chamados similares" e `kb_index` para "perguntar a base" (RAG). Proximo: **`04_Lab_App`**.
