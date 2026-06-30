"""SAC Copilot — Central de Atendimento Inteligente (Databricks App).

FastAPI backend that ties the loop together:
  * READS  the AI-enriched serving table  (synced table no Lakebase, baixa latencia)
  * WRITES new tickets to the OLTP table   (Lakebase)
  * Vector Search for similar tickets and knowledge-base RAG

Tabelas configuraveis por env (veja app.yaml): SERVING_TABLE e OLTP_TABLE.
"""
import os
import uuid
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import db
import ai

app = FastAPI(title="SAC Copilot")

ENRICHED = os.getenv("SERVING_TABLE", "serving.tickets_enriched")  # synced table (schema.tabela no Postgres)
RAW = os.getenv("OLTP_TABLE", "tickets_raw")                      # tabela OLTP onde o app grava (definir no app.yaml)
HERE = os.path.dirname(__file__)

LIST_COLS = ("ticket_id, created_at, customer_name, channel, product, subject, status, "
             "categoria_ia, sentimento_ia, urgencia_ia, resumo_ia")


class NewTicket(BaseModel):
    customer_name: str
    customer_email: str = ""
    channel: str = "app"
    product: str = ""
    subject: str
    description: str


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/stats")
def stats():
    rows = db.query(f"""
        SELECT count(*) AS total,
               count(*) FILTER (WHERE status IN ('aberto','em_andamento')) AS abertos,
               count(*) FILTER (WHERE urgencia_ia = 'alta')   AS urgentes
        FROM {ENRICHED}""")
    pend = db.query(f"""SELECT count(*) AS pendentes FROM {RAW} r
        LEFT JOIN {ENRICHED} e USING (ticket_id) WHERE e.ticket_id IS NULL""")
    out = rows[0] if rows else {}
    out["pendentes"] = pend[0]["pendentes"] if pend else 0
    return out


@app.get("/api/tickets")
def list_tickets(status: str = "", q: str = "", limit: int = 200):
    where, params = [], []
    if status:
        where.append("status = %s")
        params.append(status)
    if q:
        where.append("(subject ILIKE %s OR resumo_ia ILIKE %s OR customer_name ILIKE %s)")
        params += [f"%{q}%"] * 3
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    params.append(limit)
    return db.query(
        f"SELECT {LIST_COLS} FROM {ENRICHED} {clause} ORDER BY created_at DESC LIMIT %s", params)


@app.get("/api/pending")
def pending():
    """New tickets written to OLTP, not yet triaged/synced — closes the loop visually."""
    return db.query(f"""
        SELECT r.ticket_id, r.created_at, r.customer_name, r.channel, r.product, r.subject, r.status
        FROM {RAW} r LEFT JOIN {ENRICHED} e USING (ticket_id)
        WHERE e.ticket_id IS NULL ORDER BY r.created_at DESC LIMIT 50""")


@app.get("/api/tickets/{ticket_id}")
def get_ticket(ticket_id: str):
    rows = db.query(f"SELECT * FROM {ENRICHED} WHERE ticket_id = %s", [ticket_id])
    if rows:
        return rows[0]
    raw = db.query(f"SELECT * FROM {RAW} WHERE ticket_id = %s", [ticket_id])
    if raw:
        r = raw[0]
        r["_pending"] = True
        return r
    raise HTTPException(404, "Chamado nao encontrado")


@app.post("/api/tickets")
def create_ticket(t: NewTicket):
    tid = "WEB-" + uuid.uuid4().hex[:8].upper()
    db.execute(f"""INSERT INTO {RAW}
        (ticket_id, created_at, customer_name, customer_email, customer_id,
         channel, product, subject, description, status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'aberto')""",
        [tid, datetime.utcnow(), t.customer_name, t.customer_email,
         "CUST-WEB", t.channel, t.product, t.subject, t.description])
    return {"ticket_id": tid, "status": "aberto",
            "message": "Chamado gravado no Lakebase (tickets_raw). Rode a triagem GenAI para enriquece-lo."}


@app.get("/api/tickets/{ticket_id}/similar")
def ticket_similar(ticket_id: str):
    rows = db.query(f"SELECT description FROM {ENRICHED} WHERE ticket_id = %s", [ticket_id])
    if not rows:
        rows = db.query(f"SELECT description FROM {RAW} WHERE ticket_id = %s", [ticket_id])
    if not rows:
        raise HTTPException(404, "Chamado nao encontrado")
    return {"results": ai.similar_tickets(rows[0]["description"], exclude_id=ticket_id)}


class Question(BaseModel):
    question: str


@app.post("/api/kb/ask")
def kb_ask(payload: Question):
    if not payload.question.strip():
        raise HTTPException(400, "Pergunta vazia")
    return ai.ask_kb(payload.question)


# --- static frontend (mounted last so /api/* wins) ---
@app.get("/")
def index():
    return FileResponse(os.path.join(HERE, "static", "index.html"))


app.mount("/", StaticFiles(directory=os.path.join(HERE, "static")), name="static")
