"""Fixture dei test: database, log e workspace in una cartella temporanea per ogni test.

Nessun test usa il database reale, git o le CLI vere: gli agenti sono il provider "fake"
(un processo Python) e git è sostituito da FakeGit o da un runner finto.
"""

import os
import sys
import tempfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

# prima di importare i moduli del progetto: mai il database reale, nemmeno all'import
_IMPORT_TMP = Path(tempfile.mkdtemp(prefix="alnao-runner-import-"))
os.environ["DB_PATH"] = str(_IMPORT_TMP / "import.db")
os.environ["LOGS_PATH"] = str(_IMPORT_TMP / "logs")

import pytest  # noqa: E402

from python import database  # noqa: E402
from python.database import PENDING, Plan, Task, db_session, utcnow  # noqa: E402
from python.migrations import upgrade_db  # noqa: E402

# variabili che il .env dell'utente potrebbe impostare: nei test valgono i default
ENV_VARS = (
    "DB_PATH LOGS_PATH BASE_WORKSPACE_DIR ALLOWED_WORKSPACE_ROOT AGENTS_DIR REPO_URL REPO_BRANCH WORK_BRANCH "
    "REPO_WORKSPACE_DIR_NAME REPO_AGENT_LOGS_DIR GIT_SSH_KEY_PATH GIT_USER_NAME GIT_USER_EMAIL TASK_DELAY_SECONDS "
    "MAX_FIX_ATTEMPTS MAX_TASKS_PER_PLAN CLI_TIMEOUT_MINUTES VALIDATION_TIMEOUT_MINUTES WAITING_CREDITS_DELAY_MINUTES "
    "WAITING_CREDITS_MAX_RETRIES CLI_WRAPPER ENABLE_FAKE_PROVIDER CLAUDE_PERMISSION_MODE CLAUDE_ALLOWED_TOOLS "
    "CLAUDE_DISALLOWED_TOOLS CLAUDE_RESUME_SESSION WORKER_POLL_SECONDS RUN_WORKER_IN_WEB AUTO_SHUTDOWN SHUTDOWN_COMMAND "
    "WEB_HOST WEB_PORT FLASK_DEBUG WEB_USERNAME WEB_PASSWORD SECRET_KEY MODELS_GROUPS FAKE_SLOW_SECONDS"
).split()


@pytest.fixture(autouse=True)
def test_env(tmp_path, monkeypatch):
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    for name in list(os.environ):
        if name.startswith("MODELS_"):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOGS_PATH", str(tmp_path / "logs"))
    monkeypatch.setenv("BASE_WORKSPACE_DIR", str(tmp_path / "base"))
    monkeypatch.setenv("REPO_URL", "file:///repo-di-test.git")
    monkeypatch.setenv("ENABLE_FAKE_PROVIDER", "true")
    monkeypatch.setenv("TASK_DELAY_SECONDS", "0")
    monkeypatch.setenv("CLI_TIMEOUT_MINUTES", "5")
    monkeypatch.setenv("MODELS_GROUPS", "Claude")
    monkeypatch.setenv("MODELS_Claude", "claude:sonnet|Claude Sonnet,claude:opus|Claude Opus")
    database.configure_database(tmp_path / "test.db")
    upgrade_db()
    yield tmp_path
    db_session.remove()


@pytest.fixture
def make_plan(tmp_path):
    def _make(models=("fake:ok",), **fields):
        plan = Plan(
            id=fields.pop("id", f"plan-{len(db_session.query(Plan).all()) + 1:04d}"),
            title=fields.pop("title", "Piano di test"),
            branch=fields.pop("branch", "main"),
            work_branch=fields.pop("work_branch", "lavoro"),
            base_dir=fields.pop("base_dir", str(tmp_path / "base" / "p")),
            repo_url=fields.pop("repo_url", "file:///repo-di-test.git"),
            schedule_time=fields.pop("schedule_time", utcnow()),
            commit_prefix=fields.pop("commit_prefix", "runner"),
            commit_suffix=fields.pop("commit_suffix", " - test"),
            task_delay_seconds=fields.pop("task_delay_seconds", 0),
            status=fields.pop("status", PENDING),
            created_at=utcnow(),
            **fields,
        )
        db_session.add(plan)
        for order, model in enumerate(models, start=1):
            db_session.add(
                Task(plan_id=plan.id, step_order=order, agent="DefaultAgent", model=model,
                     prompt=f"Task numero {order}", commit_msg=f"passo {order}", status=PENDING)
            )
        db_session.commit()
        return plan

    return _make


def tasks_of(plan) -> list[Task]:
    return db_session.query(Task).filter_by(plan_id=plan.id).order_by(Task.step_order).all()


class FakeGit:
    """Sostituto di GitManager: registra le chiamate, "clona" creando la cartella .git."""

    instances: list["FakeGit"] = []

    def __init__(self, repo_url, workspace_dir, log_cb):
        self.repo_url = repo_url
        self.workspace = Path(workspace_dir)
        self.calls: list[tuple] = []
        self.commits: list[str] = []
        FakeGit.instances.append(self)

    def has_repo(self):
        return (self.workspace / ".git").is_dir()

    def local_branch_exists(self, branch):
        return self.has_repo()

    def clone_or_pull(self, branch):
        self.calls.append(("clone_or_pull", branch))
        (self.workspace / ".git").mkdir(parents=True, exist_ok=True)

    def setup_work_branch(self, main_branch, work_branch):
        self.calls.append(("setup_work_branch", main_branch, work_branch))

    def resume_work_branch(self, work_branch):
        self.calls.append(("resume_work_branch", work_branch))

    def head(self):
        return self.commits[-1] if self.commits else "base"

    def commit_step(self, message):
        self.calls.append(("commit", message))
        self.commits.append(f"hash{len(self.commits) + 1}")
        return self.commits[-1]

    def diff_name_status(self, base_ref):
        return "A\tfake-output/step-1.txt"

    def push(self, branch):
        self.calls.append(("push", branch))


@pytest.fixture
def fake_git():
    FakeGit.instances.clear()
    return FakeGit
