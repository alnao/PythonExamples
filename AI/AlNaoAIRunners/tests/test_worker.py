"""Worker: scelta dei piani da eseguire, ripresa dopo interruzione, lock, comando finale."""

from datetime import timedelta

from conftest import tasks_of

from python import worker
from python.database import COMPLETED, PENDING, RUNNING, WAITING_CREDITS, Plan, db_session, utcnow
from python.plan_orchestrator import PlanOrchestrator


def test_piani_da_eseguire(make_plan):
    now = utcnow()
    due = make_plan(id="dovuto", schedule_time=now - timedelta(minutes=1))
    make_plan(id="futuro", schedule_time=now + timedelta(hours=1))
    waiting_due = make_plan(id="attesa-scaduta", status=WAITING_CREDITS)
    waiting_later = make_plan(id="attesa-futura", status=WAITING_CREDITS)
    waiting_user = make_plan(id="attesa-utente", status=WAITING_CREDITS)
    retries = ((waiting_due, now - timedelta(minutes=1)), (waiting_later, now + timedelta(minutes=10)), (waiting_user, None))
    for plan, retry_at in retries:
        task = tasks_of(plan)[0]
        task.status = WAITING_CREDITS
        task.retry_at = retry_at
    db_session.commit()
    assert worker.due_plan_ids(now) == [due.id, waiting_due.id]


def test_ripresa_dei_piani_interrotti(make_plan):
    plan = make_plan(status=RUNNING)
    tasks_of(plan)[0].status = RUNNING
    db_session.commit()
    assert worker.recover_interrupted() == 1
    assert db_session.get(Plan, plan.id).status == PENDING  # prima diventava FAILED
    assert tasks_of(plan)[0].status == PENDING


def test_run_cycle_esegue_e_comando_finale(make_plan, fake_git, monkeypatch, tmp_path):
    marker = tmp_path / "piani-finiti"
    monkeypatch.setenv("AUTO_SHUTDOWN", "true")
    monkeypatch.setenv("SHUTDOWN_COMMAND", f"touch {marker}")
    plan_id = make_plan().id  # run_cycle chiude la sessione alla fine del giro
    executed = worker.run_cycle(PlanOrchestrator(git_factory=fake_git, sleep=lambda s: None))
    assert executed == 1
    assert db_session.get(Plan, plan_id).status == COMPLETED
    assert marker.exists()


def test_lock_un_solo_worker():
    assert worker.worker_is_running() is False
    assert worker.acquire_lock() is True
    try:
        assert worker.acquire_lock() is False
        assert worker.worker_is_running() is True
    finally:
        worker.release_lock()
    assert worker.worker_is_running() is False
