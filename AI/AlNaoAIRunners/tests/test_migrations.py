"""Migrazioni: database nuovo e database creato dalle versioni precedenti (senza alembic_version)."""

import sqlite3

from python import database
from python.migrations import upgrade_db

LEGACY_SCHEMA = """
CREATE TABLE plans (id VARCHAR PRIMARY KEY, title VARCHAR, branch VARCHAR NOT NULL, schedule_time DATETIME NOT NULL,
    base_dir VARCHAR, commit_prefix VARCHAR, status VARCHAR, created_at DATETIME);
CREATE TABLE tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id VARCHAR NOT NULL, step_order INTEGER NOT NULL,
    agent VARCHAR NOT NULL, model VARCHAR NOT NULL, prompt TEXT NOT NULL, commit_msg VARCHAR, status VARCHAR,
    last_commit_hash VARCHAR);
INSERT INTO plans (id, title, branch, schedule_time, status)
    VALUES ('plan-vecchio', 'Vecchio', 'main', '2026-05-01 10:00:00', 'COMPLETED');
INSERT INTO tasks (plan_id, step_order, agent, model, prompt, status)
    VALUES ('plan-vecchio', 1, 'Coder', 'claude', 'x', 'COMPLETED');
"""


def columns(path, table):
    with sqlite3.connect(path) as conn:
        return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def test_database_nuovo(test_env):
    path = test_env / "test.db"
    assert {"validation_command", "stop_requested", "push_final"} <= columns(path, "plans")
    assert {"retry_at", "session_id", "cost_usd", "cancel_requested"} <= columns(path, "tasks")
    assert {"kind", "duration_seconds"} <= columns(path, "logs")


def test_database_delle_versioni_precedenti(tmp_path):
    path = tmp_path / "vecchio.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(LEGACY_SCHEMA)
    database.configure_database(path)
    upgrade_db()
    upgrade_db()  # la seconda volta non deve fare nulla
    # colonne aggiunte a mano con ALTER TABLE nelle versioni precedenti + quelle nuove
    assert {"work_branch", "task_delay_seconds", "clean_base_dir", "started_at"} <= columns(path, "plans")
    assert {"commit_after_task", "waiting_retries"} <= columns(path, "tasks")
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone() == ("0002",)
        assert conn.execute("SELECT title, status FROM plans").fetchall() == [("Vecchio", "COMPLETED")]
        assert conn.execute("SELECT waiting_retries, attempts, commit_after_task FROM tasks").fetchall() == [(0, 0, 1)]
