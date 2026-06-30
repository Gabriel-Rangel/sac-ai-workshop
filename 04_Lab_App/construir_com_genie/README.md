# Construir o app com o Genie Code (vibe code)

Aqui está o **kit** para o participante **reconstruir o app do zero** usando o agente de IA do
workspace (**Genie Code**), em vez de copiar o `app_pronto/`.

| Arquivo | O que é |
|---|---|
| `instruction.md` | **Briefing** do app (objetivo, telas, endpoints, fontes). Flexível — cada um no seu workspace. |
| `SKILL.md` | **Conhecimento** que ensina o Genie Code a construir o app (padrões Databricks + armadilhas). |

> Compare seu resultado com a solução de referência em [`../app_pronto/`](../app_pronto).

---

## Passo 1 — Instalar a SKILL no Genie Code
O Genie Code lê *skills* da **sua pasta de skills** (`/Users/<seu_email>/.assistant/skills/`).
1. Abra o **Genie Code** → menu **⋮ (três pontos)** → **Settings** → seção **Skills** →
   **Open skills folder**.
2. Crie a pasta **`sac-app-builder`** ali e cole o **`SKILL.md`** (deste diretório) dentro.
   - Caminho final: `/Users/<seu_email>/.assistant/skills/sac-app-builder/SKILL.md`
   - (Alternativa no terminal do workspace:
     `mkdir -p /Users/<seu_email>/.assistant/skills/sac-app-builder && cp SKILL.md $_/`)
3. **Recarregue o Genie Code** — a skill aparece em **Settings → Skills**.

> 💡 Já instalou o **AI Dev Kit** (Lab `02a_genie_code`)? Ele adiciona dezenas de skills
> Databricks. A `sac-app-builder` é a skill **específica deste app**.

---

## Passo 2 — A instruction
Duas opções (escolha uma):
- **(Simples)** Cole o conteúdo de **`instruction.md`** direto no chat do Genie Code como
  prompt inicial.
- **(Persistente)** Em **Settings → User instructions → Add instructions file**, aponte para
  o `instruction.md` — assim ele entra em todas as conversas.

---

## Passo 3 — Prompt inicial de exemplo
No **Genie Code (Agent mode)**, com seu SQL Warehouse selecionado, cole algo como:

```
Você é um engenheiro Databricks. Construa um Databricks App em FastAPI seguindo a skill
`sac-app-builder` e o briefing do instruction.md.

Use o MEU ambiente (não use nomes fixos):
- schema: meu, via current_user()  (ex.: gabriel_rangel)
- Lakebase: minha instância, criado pelo meu current_user (ex.: lakebase-<meu_usuario>)
- Vector Search: meu endpoint, criado pelo current_user (ex.: sac_ai_<meu_usuario>) e meus índices kb/ticket
- LLM: databricks-claude-haiku-4-5

Gere: app.yaml, main.py, db.py, ai.py, static/index.html, requirements.txt — tudo
configurável por variáveis de ambiente (sem hardcode). Comece pelo backend (rotas +
db.py + ai.py) e depois a UI. Ao final, me diga como fazer o deploy e os grants do Postgres.
```

Depois **itere** com o agente: *"adicione a aba de novo chamado"*, *"o console abriu vazio —
o que falta?"* (dica: grants no Postgres), *"deixe o endpoint do LLM configurável"*, etc.

---

## Pronto quando (definition of done)
- App abre; **KPIs + lista de chamados** aparecem (lendo a synced table do Lakebase).
- **Novo chamado** grava no OLTP.
- **Similares** e **Perguntar à base** (RAG) retornam resultados.
- Nada hardcoded — trocar o `app.yaml` aponta para outro ambiente.
