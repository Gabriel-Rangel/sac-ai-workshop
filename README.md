<h1 align="center">🎧 Workshop Hands-On Databricks — Central de Atendimento Inteligente</h1>

<p align="center">
  <img src="https://img.shields.io/badge/Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white" alt="Databricks">
  <img src="https://img.shields.io/badge/Lakebase-003366?style=for-the-badge&logo=postgresql&logoColor=white" alt="Lakebase">
  <img src="https://img.shields.io/badge/GenAI-0194E2?style=for-the-badge&logo=openai&logoColor=white" alt="GenAI">
  <img src="https://img.shields.io/badge/Vector_Search-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white" alt="Vector Search">
  <img src="https://img.shields.io/badge/Databricks_Apps-FF3621?style=for-the-badge&logo=databricks&logoColor=white" alt="Apps">
</p>

<p align="center">
  Workshop pratico de <strong>Lakebase (OLTP), GenAI, Vector Search e Databricks Apps</strong>
  aplicados a uma <strong>Central de Atendimento (SAC)</strong>, com o backend construido pelo <strong>Genie Code</strong>.
</p>

## 📋 Agenda

| # | Atividade | Duracao | Descricao |
|---|-----------|---------|-----------|
| ⚙️ | **Setup** | 5 min | Schema isolado por participante (`current_user()`) |
| 1️⃣ | **Lab 1 — Lakebase (OLTP)** | 25 min | Criar instancia, **popular `tickets_raw` no Postgres**, registrar no UC (**read replica**) |
| 2️⃣ | **Lab 2 — Lakehouse + Triagem GenAI** | 25 min | `bronze` **a partir do Lakebase** + `ai_classify` · `ai_analyze_sentiment` · `ai_query`; **Genie Code** |
| 3️⃣ | **Lab 3 — Vector Search** | 20 min | Indices KB + similares; RAG |
| 4️⃣ | **Lab 4 — Databricks App** | 25 min | Publicar o SAC Copilot (FastAPI); **synced table** (reverse ETL) |
| 🔁 | **Fechar o loop + Recap** | 15 min | Chamado novo ➜ triagem ➜ re-sync ➜ aparece triado |
| | **Total** | **~2h00** | |

---

## 🏗️ Arquitetura

O dado **nasce no Lakebase (OLTP)**, e exposto no Unity Catalog como **read replica**, vira
tabela do lakehouse, e enriquecido por **GenAI**, volta ao Lakebase (synced table) para servir
o app em baixa latencia, e alimenta a **busca semantica**.

<p align="center">
  <img src="images/architecture.png" alt="Arquitetura — Central de Atendimento Inteligente" width="95%">
</p>

```
Lakebase public.tickets_raw ──registrar no UC──► read replica (read-only)
                                                   │ CREATE TABLE AS
                                                   ▼
                                              bronze_tickets ──GenAI──► gold_tickets_enriched
                                                                          │ synced table (reverse ETL)
App ◄──le (baixa latencia)── <usuario>.tickets_enriched (synced) ◄─────────┘
                                  Vector Search: kb_index + ticket_index ──► App (RAG + similares)
```

> Fonte do diagrama: [`images/arquitetura.mmd`](images/arquitetura.mmd) (Mermaid).

---

## 📊 Modelo de Dados

| Objeto | Onde | Descricao |
|--------|------|-----------|
| `tickets_raw` | **Lakebase (Postgres)** | OLTP — chamados nascem aqui (Lab 01); read replica no UC |
| `bronze_tickets` | Lakehouse (seu schema) | criada a partir da read replica do Lakebase (Lab 02) |
| `gold_tickets_enriched` | Lakehouse | bronze + `categoria_ia`, `sentimento_ia`, `urgencia_ia`, `resumo_ia`, `resposta_sugerida_ia` |
| `kb_articles` | Lakehouse | 12 artigos de politica/FAQ — criada no **Lab 03** (base do Vector Search) |

> **Categorias:** Faturamento, Entrega, Produto/Servico, Cancelamento, Acesso/Conta, Reembolso, Elogio/Duvida.

---

## 📁 Estrutura do Repositorio

```
sac-ai-workshop/
├── 📄 README.md
├── 📄 guia_apresentador.txt               ← Jargao SAC, decisoes tecnicas, roteiro
│
├── 📂 00_Setup/
│   └── 00_configuracao_catalogo.py        ← Schema isolado via current_user()
│
├── 📂 01_Lab_Lakebase/
│   ├── 01a_lakebase_to_do.py              ← Criar instancia, popular, registrar no UC (read replica)
│   └── populate_tickets_raw.sql           ← SQL Postgres: cria + popula tickets_raw (no editor do Lakebase)
│
├── 📂 02_Lab_GenAI/
│   ├── 02a_genie_code.py                  ← Instalar AI Dev Kit + construir com Genie Code (comece aqui)
│   ├── 02b_triagem_to_do.py               ← bronze a partir do Lakebase + triagem AI (TO-DOs)
│   └── 02c_triagem_completo.py            ← Gabarito
│
├── 📂 03_Lab_VectorSearch/
│   ├── 03a_vectorsearch_to_do.py          ← cria a KB + endpoint + indices + busca (TO-DOs)
│   └── 03b_vectorsearch_completo.py       ← Gabarito (SDK)
│
├── 📂 04_Lab_App/
│   ├── main.py · db.py · ai.py · static/  ← App FastAPI (SAC Copilot)
│   ├── app.yaml · requirements.txt
│   └── 04_deploy_app.py                    ← Deploy guiado (UI + CLI)
│
├── 📂 99_Cleanup/  99_cleanup.py            ← DROP SCHEMA CASCADE (seu schema)
├── 📂 scripts/   run_sql_async · run_triagem (loop ponta a ponta)
├── 📂 resources/ JSONs (app, indices, synced table)
├── 📂 .assistant/skills/sac-triagem/       ← Skill custom do Genie Code
└── 📂 images/    arquitetura.mmd · arquitetura.png
```

---

## 🔧 Pre-requisitos

- ✅ Unity Catalog habilitado + um **SQL Warehouse serverless (UC)** — o seu (os notebooks rodam nele)
- ✅ Permissoes: `CREATE SCHEMA`; criar Lakebase, registrar catalogo, Vector Search e Databricks Apps
- ✅ Modelos: `databricks-claude-haiku-4-5` (ai_query/RAG) e `databricks-gte-large-en` (embeddings)

---

## 🚀 Como executar

1. ⚙️ Importe a pasta para o seu Workspace e rode `00_Setup/00_configuracao_catalogo`.
2. 1️⃣ **Lakebase primeiro**: crie a instancia, rode `populate_tickets_raw.sql` no editor do Lakebase, e **registre no UC** (read replica).
3. 2️⃣ Crie `bronze_tickets` **a partir da read replica** e enriqueca com GenAI (ou use o **Genie Code**).
4. 3️⃣ Crie a **base de conhecimento (KB)** + os indices de Vector Search (similares + RAG).
5. 4️⃣ Publique o app (`04_Lab_App/04_deploy_app`) e crie a **synced table** (gold ➜ Lakebase).
6. 🔁 Demo do loop: crie um chamado no app ➜ `python3 scripts/run_triagem.py` ➜ veja triado.
7. 🧹 `99_Cleanup/99_cleanup`.

---

## 👤 Isolamento por Participante

| Aspecto | Como funciona |
|---------|--------------|
| **Catalogo** | `workshop_databricks` (compartilhado) |
| **Schema** | Derivado de `current_user()` → ex. `gabriel_rangel` (✅ automatico nos notebooks) |
| **Lakebase** | `lakebase-<seu_nome>` + catalogo `<seu_nome>_lakebase` (read replica) |
| **App / Lakebase / VS** | Tudo no SEU espaco: `lakebase-<usuario>`, `sac_ai_<usuario>`, `workshop_databricks.<usuario>` |

---

## 🛠️ Tecnologias

| Categoria | Tecnologias |
|-----------|------------|
| **OLTP** | Lakebase (Postgres gerenciado), **read replica no UC** (registrar database), synced tables (reverse ETL) |
| **GenAI** | AI Functions (`ai_classify`, `ai_analyze_sentiment`, `ai_query`), Model Serving (Claude) |
| **Busca** | Vector Search (Delta Sync, embeddings `gte-large`), RAG |
| **App** | Databricks Apps (FastAPI + UI leve); APX como apendice opcional |
| **Dev** | Genie Code (agente no workspace) + AI Dev Kit + skill custom |

<p align="center"><em>Workshop desenvolvido por Gabriel Rangel — Solutions Engineer</em></p>
