"""Connessione a PostgreSQL: engine (pool di connessioni) e fabbrica delle sessioni."""

import os
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

# postgresql+psycopg = driver psycopg 3; in Docker l'host è il servizio "db" (vedi .env.example),
# il default serve per l'avvio locale con il solo db in Docker (porta 5434 sull'host)
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://authjwt:cambia-questa-password@localhost:5434/authjwt",
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # verifica la connessione prima di usarla (db riavviato)
)

# expire_on_commit=False: dopo il commit gli oggetti restano leggibili senza nuove query
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """Dipendenza FastAPI: una sessione per richiesta, chiusa sempre alla fine."""
    with SessionLocal() as session:
        yield session
