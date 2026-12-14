"""Schema iniziale (quello creato da create_all nelle versioni precedenti).

Idempotente: su un database nuovo crea le tabelle; su un database creato dalle versioni
precedenti (senza tabella alembic_version) crea solo le tabelle e le colonne mancanti,
al posto degli "ALTER TABLE ... ADD COLUMN" eseguiti a mano.

Revision ID: 0001
Revises:
Create Date: 2026-12-14
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def _plans_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("branch", sa.String(), nullable=False),
        sa.Column("schedule_time", sa.DateTime(), nullable=False),
        sa.Column("base_dir", sa.String(), nullable=True),
        sa.Column("commit_prefix", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("repo_url", sa.String(), nullable=True),
        sa.Column("work_branch", sa.String(), nullable=True),
        sa.Column("commit_suffix", sa.String(), nullable=True),
        sa.Column("push_final", sa.Boolean(), nullable=True, server_default=sa.false()),
        sa.Column("common_message", sa.Text(), nullable=True),
        sa.Column("task_delay_seconds", sa.Integer(), nullable=True, server_default="30"),
        sa.Column("clean_base_dir", sa.Boolean(), nullable=True, server_default=sa.false()),
    ]


def _tasks_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("plan_id", sa.String(), sa.ForeignKey("plans.id"), nullable=False),
        sa.Column("step_order", sa.Integer(), nullable=False),
        sa.Column("agent", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("commit_msg", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("last_commit_hash", sa.String(), nullable=True),
        sa.Column("commit_after_task", sa.Boolean(), nullable=True, server_default=sa.true()),
    ]


def _logs_columns() -> list[sa.Column]:
    return [
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("log_content", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    ]


TABLES = {"plans": _plans_columns, "tasks": _tasks_columns, "logs": _logs_columns}


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    existing_tables = set(inspector.get_table_names())
    for table, columns in TABLES.items():
        if table not in existing_tables:
            op.create_table(table, *columns())
            continue
        existing = {c["name"] for c in inspector.get_columns(table)}
        for column in columns():
            if column.name not in existing:
                # le chiavi primarie esistono sempre; qui arrivano solo colonne aggiunte nel tempo
                column.primary_key = False
                op.add_column(table, column)


def downgrade() -> None:
    for table in ("logs", "tasks", "plans"):
        op.drop_table(table)
