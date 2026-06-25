# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 03 — Vector Search (Completo / via SDK)
# MAGIC Cria endpoint + 2 indices Delta Sync (embeddings gerenciados) e testa a busca.

# COMMAND ----------

usuario = spark.sql("SELECT current_user()").collect()[0][0]
nome = usuario.split("@")[0].replace(".", "_").replace("-", "_").lower()
CATALOGO, SCHEMA = "workshop_databricks", nome
EMBED = "databricks-gte-large-en"
ENDPOINT = f"sac_ai_{nome}"   # endpoint por participante (ex.: sac_ai_gabriel_rangel)
spark.sql(f"USE CATALOG {CATALOGO}"); spark.sql(f"USE SCHEMA {SCHEMA}")

# COMMAND ----------

# Passo 0 — criar a base de conhecimento (KB), usada somente aqui (RAG)
spark.sql("""
CREATE OR REPLACE TABLE kb_articles AS
SELECT * FROM VALUES
 ('KB-001','Politica de Reembolso','Reembolso','Reembolsos sao processados em ate 7 dias uteis apos aprovacao. Compras canceladas em ate 7 dias (direito de arrependimento) tem estorno integral. Cobrancas indevidas confirmadas sao estornadas em ate 2 dias uteis, no mesmo meio de pagamento.'),
 ('KB-002','Prazos e Politica de Entrega','Entrega','Prazo padrao: 5 dias uteis em capitais e 8 dias uteis no interior. Atrasos acima de 48h dao direito a reenvio prioritario sem custo. O rastreamento e atualizado a cada etapa por e-mail e SMS.'),
 ('KB-003','Cancelamento de Servicos','Cancelamento','O cliente pode cancelar a qualquer momento pelo app, site ou central. Sem multa para planos sem fidelidade; com fidelidade a multa e proporcional. Confirmacao por e-mail em ate 24h.'),
 ('KB-004','Recuperacao de Acesso e Senha','Acesso/Conta','Para redefinir a senha use Esqueci minha senha na tela de login. O link chega por e-mail em ate 5 minutos (verifique o spam). Contas bloqueadas sao liberadas em 30 minutos ou na hora pela central.'),
 ('KB-005','Contestacao de Cobranca na Fatura','Faturamento','Cobrancas nao reconhecidas podem ser contestadas em ate 90 dias. A analise leva ate 5 dias uteis. Se confirmada a cobranca indevida, o valor e estornado e juros removidos. Guarde o protocolo.'),
 ('KB-006','Suporte Tecnico - Internet','Produto/Servico','Para instabilidade: reinicie o roteador por 30s, verifique cabos e teste em outro dispositivo. Quedas recorrentes geram chamado tecnico com visita em ate 48h. Interrupcoes de area geram abatimento.'),
 ('KB-007','Garantia de Produtos','Produto/Servico','Produtos tem garantia legal de 90 dias mais a do fabricante. Defeitos de fabricacao dao direito a troca ou reparo. A coleta do produto com defeito e gratuita. Prazo de troca: ate 7 dias uteis.'),
 ('KB-008','Programa de Pontos e Fidelidade','Elogio/Duvida','A cada R$ 1 em compras voce acumula 1 ponto. Pontos podem ser trocados por descontos e produtos no catalogo. Pontos expiram em 12 meses. Saldo consultado no app na aba Fidelidade.'),
 ('KB-009','Upgrade e Mudanca de Plano','Elogio/Duvida','O upgrade e imediato e cobrado proporcionalmente no ciclo atual. O downgrade vale a partir do proximo ciclo. Mudancas pelo app sem custo de adesao.'),
 ('KB-010','Cobranca Duplicada','Faturamento','Em cobranca duplicada, o valor extra e estornado integralmente em ate 2 dias uteis apos a confirmacao. Nao e necessario pagar a segunda cobranca. Registre o protocolo.'),
 ('KB-011','Tom de Voz no Atendimento','Interno','Cumprimente pelo nome, demonstre empatia, confirme o problema, apresente a solucao com prazos claros e finalize verificando se ajudou. Para clientes irritados, acolha antes de resolver.'),
 ('KB-012','Escalonamento e Prioridades','Interno','Cobranca indevida acima de R$ 500, falhas de servico acima de 24h ou clientes em tom juridico sao ALTA urgencia. Reclamacoes em redes sociais / Reclame Aqui sao escaladas em ate 2h.')
 AS t(article_id, title, category, content)
""")
print("kb_articles:", spark.table("kb_articles").count(), "artigos")

# COMMAND ----------

spark.sql("ALTER TABLE kb_articles SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")
spark.sql("ALTER TABLE gold_tickets_enriched SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")

# COMMAND ----------

from databricks.vector_search.client import VectorSearchClient
vsc = VectorSearchClient()
try:
    vsc.create_endpoint(name=ENDPOINT, endpoint_type="STANDARD")
except Exception as e:
    print("endpoint:", e)

# COMMAND ----------

vsc.create_delta_sync_index(
    endpoint_name=ENDPOINT, index_name=f"{CATALOGO}.{SCHEMA}.kb_index",
    source_table_name=f"{CATALOGO}.{SCHEMA}.kb_articles", pipeline_type="TRIGGERED",
    primary_key="article_id", embedding_source_column="content",
    embedding_model_endpoint_name=EMBED)

vsc.create_delta_sync_index(
    endpoint_name=ENDPOINT, index_name=f"{CATALOGO}.{SCHEMA}.ticket_index",
    source_table_name=f"{CATALOGO}.{SCHEMA}.gold_tickets_enriched", pipeline_type="TRIGGERED",
    primary_key="ticket_id", embedding_source_column="description",
    embedding_model_endpoint_name=EMBED)

# COMMAND ----------

idx = vsc.get_index(ENDPOINT, f"{CATALOGO}.{SCHEMA}.kb_index")
print(idx.similarity_search(query_text="como cancelar sem multa?",
                            columns=["title", "content"], num_results=2))
