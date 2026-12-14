"""Worker: esegue i piani schedulati, uno alla volta, in un processo separato dal web.

Avvio:  python -m python.worker   (dalla cartella del progetto)

- un lock su file impedisce due worker contemporanei (anche web con RUN_WORKER_IN_WEB=true);
- all'avvio i piani rimasti RUNNING (processo interrotto, riavvio della macchina) tornano in coda
  e riprendono dal primo task non completato (prima venivano segnati FAILED);
- i piani in WAITING_CREDITS ripartono quando arriva il retry_at del task in attesa, senza
  tenere fermo il worker con uno sleep di ore.
"""

import fcntl
import os
import subprocess
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.blocking import BlockingScheduler

from python.config import settings
from python.database import PENDING, RUNNING, WAITING_CREDITS, Plan, Task, db_session, utcnow
from python.logger import get_logger, setup_logging
from python.migrations import upgrade_db
from python.plan_orchestrator import PlanOrchestrator

logger = get_logger(__name__)
ACTIVE_STATUSES = (PENDING, RUNNING, WAITING_CREDITS)
_lock_file = None  # tenuto aperto per tutta la vita del processo


def lock_path():
    return settings().logs_path / "worker.lock"


def acquire_lock() -> bool:
    global _lock_file
    path = lock_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a+")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return False
    handle.seek(0)
    handle.truncate()
    handle.write(str(os.getpid()))
    handle.flush()
    _lock_file = handle
    return True


def release_lock() -> None:
    global _lock_file
    if _lock_file is not None:
        fcntl.flock(_lock_file, fcntl.LOCK_UN)
        _lock_file.close()
        _lock_file = None


def worker_is_running() -> bool:
    """Vero se un worker tiene il lock (usato dalla pagina web per un avviso)."""
    path = lock_path()
    if not path.exists():
        return False
    with open(path, "a+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        fcntl.flock(handle, fcntl.LOCK_UN)
    return False


def recover_interrupted() -> int:
    """Piani e task rimasti RUNNING dopo un'interruzione tornano PENDING (ripresa, non FAILED)."""
    plans = db_session.query(Plan).filter(Plan.status == RUNNING).all()
    for plan in plans:
        logger.warning("Piano %s interrotto: torna in coda e riprenderà dal primo task non completato", plan.id)
        plan.status = PENDING
    for task in db_session.query(Task).filter(Task.status == RUNNING).all():
        task.status = PENDING
    db_session.commit()
    return len(plans)


def due_plan_ids(now=None) -> list[str]:
    """Piani da eseguire ora: PENDING schedulati, WAITING_CREDITS con il nuovo tentativo scaduto."""
    now = now or utcnow()
    pending = (
        db_session.query(Plan.id)
        .filter(Plan.status == PENDING, Plan.schedule_time <= now)
        .order_by(Plan.schedule_time)
        .all()
    )
    waiting = (
        db_session.query(Plan.id)
        .join(Task, Task.plan_id == Plan.id)
        .filter(
            Plan.status == WAITING_CREDITS,
            Task.status == WAITING_CREDITS,
            Task.retry_at.is_not(None),
            Task.retry_at <= now,
        )
        .distinct()
        .all()
    )
    return [row.id for row in pending] + [row.id for row in waiting]


def run_shutdown_command() -> None:
    """Comando finale (SHUTDOWN_COMMAND) quando non restano piani attivi: spegnimento o notifica."""
    cfg = settings()
    if not (cfg.auto_shutdown and cfg.shutdown_command):
        return
    if db_session.query(Plan).filter(Plan.status.in_(ACTIVE_STATUSES)).count():
        return
    logger.info("Nessun piano attivo: eseguo SHUTDOWN_COMMAND: %s", cfg.shutdown_command)
    subprocess.run(cfg.shutdown_command, shell=True, check=False, timeout=300)


def run_cycle(orchestrator: PlanOrchestrator | None = None) -> int:
    """Un giro del worker: esegue in sequenza i piani pronti. Restituisce quanti ne ha eseguiti."""
    orchestrator = orchestrator or PlanOrchestrator()
    executed = 0
    try:
        for plan_id in due_plan_ids():
            logger.info("Avvio del piano %s", plan_id)
            orchestrator.execute_plan(plan_id)
            executed += 1
        if executed:
            run_shutdown_command()
    except Exception:
        logger.exception("Errore nel ciclo del worker")
    finally:
        db_session.remove()
    return executed


def start_in_background() -> BackgroundScheduler | None:
    """Worker dentro il processo web (RUN_WORKER_IN_WEB=true), se nessun altro worker è attivo."""
    if not acquire_lock():
        logger.warning("Un altro worker è già attivo: il web non avvia il proprio")
        return None
    recover_interrupted()
    db_session.remove()
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_cycle, "interval", seconds=settings().worker_poll_seconds, max_instances=1, coalesce=True)
    scheduler.start()
    logger.info("Worker avviato nel processo web: controllo ogni %s secondi", settings().worker_poll_seconds)
    return scheduler


def main() -> None:
    setup_logging()
    upgrade_db()
    if not acquire_lock():
        logger.error("Un altro worker è già attivo (lock %s): esco", lock_path())
        raise SystemExit(1)
    recovered = recover_interrupted()
    db_session.remove()
    poll = settings().worker_poll_seconds
    logger.info("Worker avviato (PID %s): controllo ogni %s secondi, %s piani ripresi", os.getpid(), poll, recovered)
    scheduler = BlockingScheduler()
    # primo giro subito, poi ogni WORKER_POLL_SECONDS
    scheduler.add_job(
        run_cycle, "interval", seconds=poll, max_instances=1, coalesce=True, next_run_time=datetime.now().astimezone()
    )
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Worker fermato")
    finally:
        release_lock()


if __name__ == "__main__":
    main()
