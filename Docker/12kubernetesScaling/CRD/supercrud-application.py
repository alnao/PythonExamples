"""
SuperCrud: API REST CRUD (FastAPI) su un database PostgreSQL condiviso da tutte le repliche.

Ogni richiesta prende una connessione dal pool (psycopg 3): le richieste concorrenti non
condividono cursori e un errore SQL annulla solo la propria transazione. All'avvio aspetta
PostgreSQL fino a 60 secondi e crea le tabelle, poi risponde su /healthz (readinessProbe).
"""
import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

POD_NAME = os.getenv("HOSTNAME", "locale")
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS items (id SERIAL PRIMARY KEY, name TEXT NOT NULL, description TEXT)",
    "CREATE TABLE IF NOT EXISTS logs (id SERIAL PRIMARY KEY, pod_name TEXT, description TEXT)",
)

pool = ConnectionPool(
    kwargs={
        "host": os.getenv("DB_HOST", "localhost"),
        "port": os.getenv("DB_PORT", "5432"),
        "dbname": os.getenv("DB_NAME", "mydb"),
        "user": os.getenv("DB_USER", "admin"),
        "password": os.getenv("DB_PASSWORD", ""),
    },
    min_size=1,
    max_size=5,
    open=False,
)


@asynccontextmanager
async def lifespan(app):
    pool.open(wait=True, timeout=60)
    with pool.connection() as conn:
        # più repliche possono partire insieme: il lock evita CREATE TABLE concorrenti
        conn.execute("SELECT pg_advisory_xact_lock(1212)")
        for sql in SCHEMA:
            conn.execute(sql)
    yield
    pool.close()


app = FastAPI(title="supercrud", lifespan=lifespan)


class Item(BaseModel):
    id: int | None = None
    name: str
    description: str | None = None


@app.get("/healthz")
def healthz():
    with pool.connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok", "pod": POD_NAME}


@app.get("/")
def root():
    """Scrive nella tabella logs quale pod ha risposto: utile per vedere il bilanciamento tra le repliche."""
    description = f"Eseguito il {datetime.now():%Y-%m-%d %H:%M:%S}"
    with pool.connection() as conn:
        conn.execute("INSERT INTO logs (pod_name, description) VALUES (%s, %s)", (POD_NAME, description))
    return {"pod": POD_NAME, "message": "Insert OK"}


@app.get("/items", response_model=list[Item])
def read_items():
    with pool.connection() as conn:
        rows = conn.execute("SELECT id, name, description FROM items ORDER BY id").fetchall()
    return [Item(id=r[0], name=r[1], description=r[2]) for r in rows]


@app.post("/items", response_model=Item)
def create_item(item: Item):
    with pool.connection() as conn:
        item.id = conn.execute(
            "INSERT INTO items (name, description) VALUES (%s, %s) RETURNING id",
            (item.name, item.description),
        ).fetchone()[0]
    return item


@app.get("/items/{item_id}", response_model=Item)
def read_item(item_id: int):
    with pool.connection() as conn:
        row = conn.execute("SELECT id, name, description FROM items WHERE id = %s", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return Item(id=row[0], name=row[1], description=row[2])


@app.delete("/items/{item_id}")
def delete_item(item_id: int):
    with pool.connection() as conn:
        eliminati = conn.execute("DELETE FROM items WHERE id = %s", (item_id,)).rowcount
    if not eliminati:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"status": "deleted"}
