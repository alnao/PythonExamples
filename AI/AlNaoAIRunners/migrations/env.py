"""Ambiente Alembic: usa la connessione passata da python/migrations.py oppure DB_PATH del .env."""

import sys
from pathlib import Path

from alembic import context
from sqlalchemy import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from python.config import settings  # noqa: E402
from python.database import Base  # noqa: E402

target_metadata = Base.metadata


def run_migrations(connection) -> None:
    # render_as_batch: su SQLite alter_column/drop_column richiedono la ricreazione della tabella
    context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    run_migrations(connection)
else:
    engine = create_engine(f"sqlite:///{settings().db_path}")
    with engine.begin() as conn:
        run_migrations(conn)
