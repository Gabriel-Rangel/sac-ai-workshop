"""Lakebase (Postgres) connectivity for the SAC Copilot app.

Funciona com Lakebase **autoscale** e **provisioned**:
  * Databricks App: o resource **Database** injeta PGHOST/PGUSER/PGPASSWORD —
    usamos essas credenciais diretamente (vale p/ autoscale e provisioned).
  * Fallback (provisioned / dev local sem PGPASSWORD): gera um token OAuth via REST.
"""
import os
import time
import uuid
import threading

import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from databricks.sdk.core import Config

INSTANCE = os.getenv("LAKEBASE_INSTANCE", "lakebase-CHANGEME")  # definido no app.yaml
PG_DB = os.getenv("PGDATABASE", "databricks_postgres")

_cfg = Config()
_BASE = _cfg.host.rstrip("/")
if not _BASE.startswith("http"):
    _BASE = "https://" + _BASE

_lock = threading.Lock()
_state = {"token": None, "exp": 0.0, "host": None, "user": None}


def _auth():
    h = _cfg.authenticate()
    h["Content-Type"] = "application/json"
    return h


def _rest(method, path, **kw):
    r = requests.request(method, f"{_BASE}{path}", headers=_auth(), timeout=30, **kw)
    r.raise_for_status()
    return r.json() if r.text else {}


def _resolve_host():
    if os.getenv("PGHOST"):
        return os.getenv("PGHOST")
    inst = _rest("GET", f"/api/2.0/database/instances/{INSTANCE}")
    return inst.get("read_write_dns")


def _resolve_user():
    u = os.getenv("PGUSER") or os.getenv("DATABRICKS_CLIENT_ID")
    if u:
        return u
    me = _rest("GET", "/api/2.0/preview/scim/v2/Me")
    return me.get("userName")


def _refresh():
    cred = _rest("POST", "/api/2.0/database/credentials",
                 json={"request_id": str(uuid.uuid4()), "instance_names": [INSTANCE]})
    _state.update(token=cred["token"], exp=time.time() + 50 * 60,
                  host=_resolve_host(), user=_resolve_user())


def _bearer():
    # token OAuth do app (service principal), usado como SENHA do Postgres no Lakebase
    return _cfg.authenticate()["Authorization"].split(" ", 1)[1]


def get_conn():
    # 1) App com resource Database: PGHOST/PGUSER injetados; senha = PGPASSWORD (se houver)
    #    ou o token OAuth do service principal (Lakebase autoscale nao injeta PGPASSWORD).
    host = os.getenv("PGHOST")
    user = os.getenv("PGUSER") or os.getenv("DATABRICKS_CLIENT_ID")
    if host and user:
        pwd = os.getenv("PGPASSWORD") or _bearer()
        return psycopg2.connect(
            host=host, port=int(os.getenv("PGPORT", "5432")), dbname=PG_DB,
            user=user, password=pwd, sslmode="require",
            cursor_factory=RealDictCursor, connect_timeout=10)
    # 2) Fallback: gera token via REST (Lakebase provisioned / dev local)
    with _lock:
        if not _state["token"] or time.time() > _state["exp"]:
            _refresh()
    return psycopg2.connect(
        host=_state["host"], port=int(os.getenv("PGPORT", "5432")), dbname=PG_DB,
        user=_state["user"], password=_state["token"], sslmode="require",
        cursor_factory=RealDictCursor, connect_timeout=10,
    )


def query(sql, params=None):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
            return [dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def execute(sql, params=None):
    conn = get_conn()
    try:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(sql, params or ())
    finally:
        conn.close()
