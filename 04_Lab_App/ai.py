"""GenAI helpers: Vector Search (RAG / similar tickets) + LLM, via REST.

Uses REST so no extra packages are needed beyond databricks-sdk + requests.
Auth (host + token) comes from databricks.sdk.core.Config — works locally
(profile) and in a Databricks App (service principal).
"""
import os
import requests
from databricks.sdk.core import Config

_cfg = Config()
_BASE = _cfg.host.rstrip("/")
if not _BASE.startswith("http"):
    _BASE = "https://" + _BASE
VS_ENDPOINT = os.getenv("VS_ENDPOINT", "vs-CHANGEME")  # definido no app.yaml
KB_INDEX = os.getenv("KB_INDEX", "workshop_databricks.CHANGEME.kb_index")
TICKET_INDEX = os.getenv("TICKET_INDEX", "workshop_databricks.CHANGEME.ticket_index")
LLM_ENDPOINT = os.getenv("LLM_ENDPOINT", "databricks-claude-haiku-4-5")


def _headers():
    h = _cfg.authenticate()
    h["Content-Type"] = "application/json"
    return h


def vs_search(index_name, query_text, columns, num_results=5, filters=None):
    body = {"columns": columns, "query_text": query_text, "num_results": num_results}
    if filters:
        body["filters_json"] = filters if isinstance(filters, str) else __import__("json").dumps(filters)
    r = requests.post(
        f"{_BASE}/api/2.0/vector-search/indexes/{index_name}/query",
        headers=_headers(), json=body, timeout=30)
    r.raise_for_status()
    d = r.json()
    cols = [c["name"] for c in d.get("manifest", {}).get("columns", [])]
    return [dict(zip(cols, row)) for row in d.get("result", {}).get("data_array", [])]


def similar_tickets(description, exclude_id=None, num_results=5):
    rows = vs_search(
        TICKET_INDEX, description,
        ["ticket_id", "subject", "description", "categoria_ia", "status", "resolution"],
        num_results=num_results + 1)
    out = [r for r in rows if r.get("ticket_id") != exclude_id]
    return out[:num_results]


def kb_search(question, num_results=3):
    return vs_search(KB_INDEX, question,
                     ["article_id", "title", "content", "category"], num_results=num_results)


def chat(messages, max_tokens=500, temperature=0.2):
    r = requests.post(
        f"{_BASE}/serving-endpoints/{LLM_ENDPOINT}/invocations",
        headers=_headers(),
        json={"messages": messages, "max_tokens": max_tokens, "temperature": temperature},
        timeout=60)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def ask_kb(question):
    """RAG: retrieve KB context, answer in pt-BR with citations."""
    docs = kb_search(question, num_results=3)
    context = "\n\n".join(f"[{d['title']}] {d['content']}" for d in docs)
    answer = chat([
        {"role": "system", "content": (
            "Voce e um assistente do SAC. Responda em portugues do Brasil, de forma objetiva e "
            "cordial, USANDO SOMENTE o contexto fornecido. Se a resposta nao estiver no contexto, "
            "diga que nao encontrou e oriente abrir um chamado. Cite o titulo do artigo usado.")},
        {"role": "user", "content": f"Contexto:\n{context}\n\nPergunta: {question}"},
    ], max_tokens=400)
    return {"answer": answer, "sources": [{"title": d["title"], "category": d["category"]} for d in docs]}
