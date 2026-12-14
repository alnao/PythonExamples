"""Aggiorna lo schema del database all'ultima migrazione Alembic (chiamato da web e worker all'avvio)."""

from alembic import command
from alembic.config import Config

from python.config import PROJECT_DIR
from python.database import get_engine


def upgrade_db() -> None:
    config = Config(str(PROJECT_DIR / "alembic.ini"))
    with get_engine().begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
