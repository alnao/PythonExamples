"""SingleStepRunner con il provider fake (processo reale) in un workspace temporaneo."""

import threading
import time
from datetime import timedelta

from conftest import tasks_of

from python.database import COMPLETED, FAILED, PENDING, SKIPPED, STOPPED, WAITING_CREDITS, Log, Plan, Task, db_session, utcnow
from python.logger import plan_logs_dir
from python.single_step_runner import RESUME_PROMPT, SingleStepRunner


def make_runner(plan, tmp_path):
    workspace = tmp_path / "ws"
    workspace.mkdir(exist_ok=True)
    logs = []
    return SingleStepRunner(plan, workspace, logs.append), workspace, logs


def test_task_ok_scrive_report_e_log(make_plan, tmp_path):
    plan = make_plan(models=("fake:ok",))
    runner, workspace, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == COMPLETED
    assert task.status == COMPLETED and task.attempts == 1 and task.exit_code == 0
    assert task.started_at and task.finished_at
    assert (workspace / "fake-output" / "step-1.txt").exists()
    # report locale e copia nel repository (contesto dei task successivi)
    assert list(plan_logs_dir(plan).glob("task*.md"))
    assert list(runner.repo_logs_dir.glob("task1-*.md"))
    entry = db_session.query(Log).filter_by(task_id=task.id).one()
    assert entry.kind == "cli" and entry.exit_code == 0


def test_errore_della_cli_e_un_fallimento(make_plan, tmp_path):
    # prima il codice di uscita era ignorato: il task risultava completato e veniva committato
    plan = make_plan(models=("fake:fail",))
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == FAILED
    assert "exit 1" in task.error_message and "Errore simulato" in task.error_message


def test_stop_failure(make_plan, tmp_path):
    plan = make_plan(models=("fake:stop-failure",))
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == FAILED
    assert "STOP_FAILURE" in task.error_message


def test_modello_sconosciuto(make_plan, tmp_path):
    plan = make_plan(models=("openai:gpt",))
    runner, _, _ = make_runner(plan, tmp_path)
    assert runner.run_task(tasks_of(plan)[0]) == FAILED


def test_rate_limit_programma_il_nuovo_tentativo_senza_attendere(make_plan, tmp_path):
    plan = make_plan(models=("fake:rate-limit",))
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    start = time.monotonic()
    assert runner.run_task(task) == WAITING_CREDITS
    assert time.monotonic() - start < 20  # prima: time.sleep di minuti dentro il worker
    assert task.waiting_retries == 1
    assert timedelta(minutes=4) < task.retry_at - utcnow() <= timedelta(minutes=5)
    # il report viene salvato anche in WAITING_CREDITS
    assert list(plan_logs_dir(plan).glob("task*.md"))
    # secondo rate limit: attesa doppia
    runner.run_task(task)
    assert task.waiting_retries == 2
    assert task.retry_at - utcnow() > timedelta(minutes=9)


def test_rate_limit_finiti_i_tentativi_aspetta_l_utente(make_plan, tmp_path, monkeypatch):
    monkeypatch.setenv("WAITING_CREDITS_MAX_RETRIES", "1")
    plan = make_plan(models=("fake:rate-limit",))
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    runner.run_task(task)
    assert task.retry_at is not None
    runner.run_task(task)
    assert task.status == WAITING_CREDITS and task.retry_at is None


def test_validazione_con_correzione(make_plan, tmp_path):
    plan = make_plan(models=("fake:fix-on-retry",), validation_command="test -f fake-output/fixed.flag", max_fix_attempts=2)
    runner, workspace, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == COMPLETED
    assert task.attempts == 2
    assert (workspace / "fake-output" / "fixed.flag").exists()
    kinds = [e.kind for e in db_session.query(Log).filter_by(task_id=task.id).order_by(Log.id)]
    assert kinds == ["cli", "validation", "cli", "validation"]


def test_validazione_fallita_dopo_i_tentativi(make_plan, tmp_path):
    plan = make_plan(models=("fake:ok",), validation_command="exit 1", max_fix_attempts=1)
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == FAILED
    assert task.attempts == 2
    assert "Validazione fallita dopo 1" in task.error_message


def _request_after(delay, action):
    """Simula il web: dopo un po' scrive nel database da un altro thread (con una sua sessione)."""

    def run():
        time.sleep(delay)
        action()
        db_session.commit()
        db_session.remove()

    thread = threading.Thread(target=run)
    thread.start()
    return thread


def test_salta_durante_l_esecuzione(make_plan, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLOW_SECONDS", "60")
    plan = make_plan(models=("fake:slow",))
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    task_id = task.id
    thread = _request_after(1, lambda: setattr(db_session.get(Task, task_id), "cancel_requested", True))
    start = time.monotonic()
    assert runner.run_task(task) == SKIPPED
    thread.join()
    assert time.monotonic() - start < 30
    assert task.status == SKIPPED


def test_stop_del_piano_rimette_il_task_in_coda(make_plan, tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLOW_SECONDS", "60")
    plan = make_plan(models=("fake:slow",))
    runner, _, _ = make_runner(plan, tmp_path)
    task = tasks_of(plan)[0]
    plan_id = plan.id
    thread = _request_after(1, lambda: setattr(db_session.get(Plan, plan_id), "stop_requested", True))
    assert runner.run_task(task) == STOPPED
    thread.join()
    assert task.status == PENDING


def test_resume_della_sessione_claude(make_plan, tmp_path):
    plan = make_plan(models=("claude:sonnet",))
    task = tasks_of(plan)[0]
    task.waiting_retries = 1
    task.session_id = "sessione-1"
    db_session.commit()
    seen = {}

    class FakeClaude:
        supports_resume = True

        def execute(self, prompt, log_cb, cwd=None, timeout_seconds=None, should_cancel=None, resume_session_id=None):
            from python.providers import CLIResult

            seen.setdefault("calls", []).append((prompt, resume_session_id))
            return CLIResult(code=0, stdout="ok", stderr="", text="ok", session_id="sessione-1", cost_usd=0.5)

        def is_rate_limited(self, result):
            return False

        def label(self):
            return "claude:sonnet"

    runner = SingleStepRunner(plan, tmp_path, lambda m: None, provider_factory=lambda model: FakeClaude())
    assert runner.run_task(task) == COMPLETED
    assert seen["calls"] == [(RESUME_PROMPT, "sessione-1")]
    assert task.cost_usd == 0.5
