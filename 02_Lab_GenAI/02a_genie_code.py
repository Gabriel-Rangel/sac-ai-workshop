# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 — Triagem GenAI · comece pelo **Genie Code**
# MAGIC
# MAGIC O **Genie Code** e o agente de codificacao de IA dentro do workspace (notebooks, SQL
# MAGIC editor, editor de Pipelines, dashboards). Modo **Agent** planeja e executa tarefas
# MAGIC multi-etapa. Docs: https://docs.databricks.com/aws/en/genie-code/
# MAGIC
# MAGIC > Diferente do **Genie Spaces** (BI em linguagem natural). Aqui e o agente que *escreve
# MAGIC > e roda o codigo* para voce.
# MAGIC >
# MAGIC > Neste lab voce instala o **AI Dev Kit** e usa o Genie Code para construir a triagem.
# MAGIC > Prefere fazer na mao? Veja `02b_triagem_to_do` (exercicios) e `02c_triagem_completo` (gabarito).

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 0 — Turbine o Genie Code com o **Databricks AI Dev Kit**
# MAGIC O **AI Dev Kit** traz dezenas de *skills* prontas (Lakebase, Vector Search, Apps,
# MAGIC Pipelines, AI Functions, Asset Bundles...) que o Genie Code passa a dominar. Instale
# MAGIC uma vez por usuario:
# MAGIC
# MAGIC **1) Registrar a pasta de Skills**
# MAGIC - No painel do **Genie Code**, abra o menu **⋮ (tres pontos)** > **Settings**.
# MAGIC - Na secao **Skills**, clique em **Open skills folder** e confirme o caminho
# MAGIC   `/Users/<seu_email>/.assistant/skills` — e ali que as skills serao instaladas.
# MAGIC
# MAGIC **2) Abrir um terminal**
# MAGIC - Clique no icone de **terminal** (`>_`) no **canto inferior direito** da tela.
# MAGIC - Garanta que esta usando o **base environment _Standard v5_**.
# MAGIC
# MAGIC **3) Clonar o repo e instalar as skills (rode no terminal)**
# MAGIC ```bash
# MAGIC # volte para a sua pasta de usuario no workspace
# MAGIC cd /Workspace/Users/<seu_email>
# MAGIC
# MAGIC git clone https://github.com/databricks-solutions/ai-dev-kit.git
# MAGIC cd ai-dev-kit
# MAGIC ./databricks-skills/install_skills.sh --install-to-genie
# MAGIC ```
# MAGIC
# MAGIC **4) Recarregue o Genie Code** — as skills do AI Dev Kit aparecem em **Settings > Skills**.
# MAGIC Agora o agente sabe os padroes Databricks ao construir os labs.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Passo 1 (UI) — usar o Genie Code para construir a triagem
# MAGIC 1. Abra um **notebook novo** e ative o **Genie Code** (icone do assistente) em **Agent mode**.
# MAGIC 2. Selecione o SEU SQL Warehouse (UC, serverless) e seu schema.
# MAGIC 3. Cole o prompt abaixo e deixe o agente gerar + rodar o SQL (bronze + gold de uma vez).

# COMMAND ----------

# MAGIC %md
# MAGIC ### Prompt sugerido (cole no Genie Code)
# MAGIC > *"No meu schema atual: (1) crie `bronze_tickets` a partir de
# MAGIC > `<seu_nome>_lakebase.public.tickets_raw` (read replica do Lakebase do Lab 01);
# MAGIC > (2) crie `gold_tickets_enriched` a partir de `bronze_tickets`, adicionando colunas com
# MAGIC > IA: `categoria_ia` (`ai_classify` entre Faturamento, Entrega, Produto/Servico,
# MAGIC > Cancelamento, Acesso/Conta, Reembolso, Elogio/Duvida), `sentimento_ia`
# MAGIC > (`ai_analyze_sentiment`, traduzido para pt-BR), e
# MAGIC > `urgencia_ia`/`resumo_ia`/`resposta_sugerida_ia` gerados por `ai_query` com
# MAGIC > `databricks-claude-haiku-4-5` retornando JSON. Defina `ticket_id` como PRIMARY KEY."*
# MAGIC
# MAGIC 👉 troque `<seu_nome>_lakebase` pelo catalogo que voce registrou no Lab 01.
# MAGIC Compare o resultado com `02c_triagem_completo.py`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bonus — ensine as convencoes do seu time ao Genie Code
# MAGIC Este repo traz uma **skill custom** em `.assistant/skills/sac-triagem/SKILL.md` com o
# MAGIC padrao de triagem (nomes de colunas `_ia`, categorias, regra de urgencia, modelo padrao).
# MAGIC
# MAGIC 1. Garanta que a pasta `.assistant/` esteja na raiz do seu repositorio/workspace.
# MAGIC 2. O Genie Code passa a **sugerir o padrao automaticamente** quando voce pedir uma triagem.
# MAGIC
# MAGIC > Venda: *o agente aprende as convencoes do seu time* — governanca + velocidade.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bonus — Dashboard AI/BI com o Genie Code
# MAGIC Peca: *"Crie um dashboard AI/BI sobre `gold_tickets_enriched` com chamados por categoria,
# MAGIC distribuicao de sentimento, % de urgencia alta e volume por canal."*
# MAGIC
# MAGIC ➡️ Para fazer na mao: `02b_triagem_to_do` / `02c_triagem_completo`. Depois: **`03_Lab_VectorSearch`**.
