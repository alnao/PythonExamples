"""Modelli SQLAlchemy e sessione del database SQLite.

db_session è una scoped_session: ogni thread (richiesta Flask, job dello scheduler) ha la sua
sessione, mentre prima un'unica sessione era condivisa tra thread (non è thread-safe).
Chi apre la sessione la chiude con db_session.remove() (teardown di Flask, fine del ciclo del worker).

Lo schema è gestito dalle migrazioni Alembic (cartella migrations/, vedi python/migrations.py).
"""

from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

from python.config import settings

Base = declarative_base()

# stati di piani e task
PENDING = "PENDING"
RUNNING = "RUNNING"
COMPLETED = "COMPLETED"
FAILED = "FAILED"
WAITING_CREDITS = "WAITING_CREDITS"
STOPPED = "STOPPED"
SKIPPED = "SKIPPED"


def utcnow() -> datetime:
    """Ora UTC senza fuso (le date già salvate nel database sono UTC "naive")."""
    return datetime.now(UTC).replace(tzinfo=None)


class Plan(Base):
    __tablename__ = "plans"
    id = Column(String, primary_key=True)
    title = Column(String, nullable=True)
    branch = Column(String, nullable=False)
    schedule_time = Column(DateTime, nullable=False)
    base_dir = Column(String, nullable=True)
    repo_url = Column(String, nullable=True)
    work_branch = Column(String, nullable=True)
    commit_prefix = Column(String, nullable=True)
    commit_suffix = Column(String, nullable=True, default=" - alnao-ai-runner")
    push_final = Column(Boolean, default=False)
    clean_base_dir = Column(Boolean, default=False)
    common_message = Column(Text, nullable=True)
    task_delay_seconds = Column(Integer, default=30)
    status = Column(String, default=PENDING)
    created_at = Column(DateTime, default=utcnow)
    # migrazione 0002: validazione, tempi, controllo dell'esecuzione
    validation_command = Column(Text, nullable=True)
    max_fix_attempts = Column(Integer, nullable=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    stop_requested = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)


class Task(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, autoincrement=True)
    plan_id = Column(String, ForeignKey("plans.id"), nullable=False)
    step_order = Column(Integer, nullable=False)
    agent = Column(String, nullable=False)
    model = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    commit_msg = Column(String, nullable=True)
    commit_after_task = Column(Boolean, default=True)
    status = Column(String, default=PENDING)
    last_commit_hash = Column(String, nullable=True)
    # migrazione 0002
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    attempts = Column(Integer, default=0)
    exit_code = Column(Integer, nullable=True)
    session_id = Column(String, nullable=True)  # sessione della CLI (Claude) per riprendere
    cost_usd = Column(Float, nullable=True)
    waiting_retries = Column(Integer, default=0)
    retry_at = Column(DateTime, nullable=True)  # quando riprovare dopo WAITING_CREDITS
    cancel_requested = Column(Boolean, default=False)  # "Salta" premuto durante l'esecuzione
    error_message = Column(Text, nullable=True)


class Log(Base):
    """Una riga per ogni esecuzione della CLI o del comando di validazione di un task."""

    __tablename__ = "logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    log_content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow)
    # migrazione 0002
    kind = Column(String, nullable=True)  # cli | validation
    command = Column(Text, nullable=True)
    exit_code = Column(Integer, nullable=True)
    duration_seconds = Column(Float, nullable=True)


SessionFactory = sessionmaker()
db_session = scoped_session(SessionFactory)
engine: Engine | None = None


def configure_database(db_path: Path | str | None = None) -> Engine:
    """Crea l'engine SQLite e collega la sessione (usato all'avvio e dai test)."""
    global engine
    path = Path(db_path) if db_path else settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    db_session.remove()
    if engine is not None:
        engine.dispose()
    # timeout: web e worker sono processi diversi, una scrittura aspetta invece di fallire subito
    engine = create_engine(
        f"sqlite:///{path}", connect_args={"timeout": 30, "check_same_thread": False}
    )
    SessionFactory.configure(bind=engine)
    return engine


def get_engine() -> Engine:
    return engine if engine is not None else configure_database()


configure_database()
