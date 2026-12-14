"""Esecuzione di un piano: preparazione del workspace git, task in sequenza, commit, report e push.

Prima esecuzione: (pulizia del workspace) -> clone/pull del main branch -> work branch.
Ripresa (dopo WAITING_CREDITS, stop o riavvio): il workspace esistente resta com'è, si torna
sul work branch e si riparte dal primo task non completato, dallo stato del file system.
"""

import shutil
import time
import traceback
from collections.abc import Callable
from pathlib import Path

from python.config import settings
from python.database import (
    COMPLETED,
    FAILED,
    PENDING,
    RUNNING,
    SKIPPED,
    STOPPED,
    WAITING_CREDITS,
    Plan,
    Task,
    db_session,
    utcnow,
)
from python.git_manager import GitManager, normalize_repo_url
from python.logger import (
    PlanLogger,
    get_logger,
    plan_folder_name,
    plan_log_path,
    plan_summary,
)
from python.security import resolve_base_dir, workspace_path
from python.single_step_runner import SingleStepRunner
from python.text_utils import commit_message

logger = get_logger(__name__)

RUNNABLE_TASK_STATUSES = (PENDING, WAITING_CREDITS, RUNNING)


class PlanOrchestrator:
    def __init__(
        self,
        git_factory: Callable[..., GitManager] = GitManager,
        runner_factory: Callable[..., SingleStepRunner] = SingleStepRunner,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self.git_factory = git_factory
        self.runner_factory = runner_factory
        self.sleep = sleep

    def _stop_requested(self, plan_id: str) -> bool:
        return bool(db_session.query(Plan.stop_requested).filter(Plan.id == plan_id).scalar())

    def _set_plan(self, plan: Plan, status: str, error: str | None = None) -> str:
        plan.status = status
        plan.error_message = error
        if status in (COMPLETED, FAILED):
            plan.finished_at = utcnow()
        db_session.commit()
        return status

    def execute_plan(self, plan_id: str) -> str | None:
        plan = db_session.get(Plan, plan_id)
        if plan is None:
            logger.warning("Piano %s non trovato", plan_id)
            return None
        cfg = settings()
        log = PlanLogger(plan)
        tasks = db_session.query(Task).filter_by(plan_id=plan.id).order_by(Task.step_order).all()
        # prima esecuzione: mai partito e nessun task eseguito (i piani delle versioni precedenti
        # non hanno started_at anche se alcuni task sono già stati eseguiti)
        # (anche un piano fallito prima del primo task, per esempio al clone, riparte da capo)
        first_run = all(t.status == PENDING and not t.started_at for t in tasks)
        plan.status = RUNNING
        plan.started_at = plan.started_at or utcnow()
        plan.error_message = None
        db_session.commit()

        try:
            return self._run(plan, tasks, log, first_run, cfg)
        except Exception as e:
            # prima questo messaggio non veniva scritto da nessuna parte (log senza titolo scartati)
            log(f"Piano fallito con eccezione: {e}")
            logger.error("Piano %s fallito:\n%s", plan.id, traceback.format_exc())
            db_session.rollback()
            plan = db_session.get(Plan, plan_id)
            return self._set_plan(plan, FAILED, str(e))

    def _run(self, plan: Plan, tasks: list[Task], log: PlanLogger, first_run: bool, cfg) -> str:
        if first_run:
            log(plan_summary(plan, tasks))
        else:
            log(f"Ripresa del piano (stato dei task: {', '.join(f'{t.step_order}={t.status}' for t in tasks)})")

        base_dir = resolve_base_dir(plan.base_dir)
        workspace = workspace_path(base_dir)
        main_branch = plan.branch
        work_branch = plan.work_branch or cfg.work_branch
        if not (plan.repo_url or cfg.repo_url):
            raise ValueError("Repository non configurato: indica l'URL nel piano o REPO_URL nel .env")
        # anche per i piani salvati prima del controllo nel form (es. "gh repo clone utente/repo")
        repo_url = normalize_repo_url(plan.repo_url or cfg.repo_url)
        if repo_url != (plan.repo_url or cfg.repo_url):
            log(f"URL del repository convertito: '{plan.repo_url or cfg.repo_url}' -> '{repo_url}'")

        if first_run and plan.clean_base_dir and workspace.exists():
            # solo il workspace del piano, mai il resto della cartella base
            log(f"Cancello il workspace '{workspace}' come richiesto (Cancella sorgente)")
            shutil.rmtree(workspace)

        git = self.git_factory(repo_url, workspace, log)
        if not first_run and git.has_repo() and git.local_branch_exists(work_branch):
            log(f"Ripresa sul work branch '{work_branch}' senza pull né merge")
            git.resume_work_branch(work_branch)
            last_hash = next((t.last_commit_hash for t in reversed(tasks) if t.last_commit_hash), None)
            if last_hash and git.head() != last_hash:
                log(f"ATTENZIONE: HEAD ({git.head()}) diverso dall'ultimo commit registrato ({last_hash})")
        else:
            log(f"Preparazione del workspace: main branch '{main_branch}', work branch '{work_branch}'")
            git.clone_or_pull(main_branch)
            git.setup_work_branch(main_branch, work_branch)

        runner = self.runner_factory(plan, workspace, log)
        pending = [t for t in tasks if t.status in RUNNABLE_TASK_STATUSES]
        for index, task in enumerate(pending):
            db_session.refresh(task)  # lo stato può essere cambiato dal web (es. "Salta")
            if task.status not in RUNNABLE_TASK_STATUSES:
                log(f"Task {task.step_order} in stato {task.status}: non viene eseguito")
                continue
            if self._stop_requested(plan.id):
                log("Piano fermato dall'utente")
                return self._set_plan(plan, STOPPED, "Fermato dall'utente")
            if task.status == WAITING_CREDITS and task.retry_at and task.retry_at > utcnow():
                log(f"Task {task.step_order} in attesa di crediti fino alle {task.retry_at:%Y-%m-%d %H:%M} UTC")
                return self._set_plan(plan, WAITING_CREDITS, "Rate limit o crediti esauriti")

            task.status = RUNNING
            db_session.commit()
            status = runner.run_task(task)

            if status == WAITING_CREDITS:
                return self._set_plan(plan, WAITING_CREDITS, "Rate limit o crediti esauriti")
            if status == STOPPED:
                return self._set_plan(plan, STOPPED, "Fermato dall'utente")
            if status == FAILED:
                return self._set_plan(plan, FAILED, f"Task {task.step_order}: {task.error_message}")
            if status == SKIPPED:
                log(f"Task {task.step_order} saltato: nessun commit")
                continue

            if task.commit_after_task:
                body = task.commit_msg or f"task {task.step_order}"
                task.last_commit_hash = git.commit_step(commit_message(plan.commit_prefix, body, plan.commit_suffix))
                db_session.commit()
                log(f"Task {task.step_order} completato. Commit: {task.last_commit_hash or 'nessuna modifica'}")
            else:
                log(f"Task {task.step_order} completato (commit non richiesto)")

            if index < len(pending) - 1:
                if not self._wait_between_tasks(plan, log, cfg):
                    return self._set_plan(plan, STOPPED, "Fermato dall'utente")

        self._final_report(plan, git, workspace, log, main_branch, work_branch, cfg)
        log("Esecuzione del piano terminata con successo")
        return self._set_plan(plan, COMPLETED)

    def _wait_between_tasks(self, plan: Plan, log: PlanLogger, cfg) -> bool:
        """Pausa tra un task e il successivo; restituisce False se nel frattempo arriva lo stop."""
        delay = plan.task_delay_seconds if plan.task_delay_seconds is not None else cfg.task_delay_seconds
        if delay <= 0:
            return True
        log(f"Attendo {delay} secondi prima del task successivo")
        for _ in range(int(delay)):
            if self._stop_requested(plan.id):
                log("Piano fermato dall'utente durante l'attesa")
                return False
            self.sleep(1)
        return True

    def _final_report(self, plan: Plan, git: GitManager, workspace: Path, log: PlanLogger, main_branch, work_branch, cfg):
        diff = git.diff_name_status(f"origin/{main_branch}")
        log(f"File modificati dal piano rispetto a origin/{main_branch}:\n{diff}" if diff else "Nessun file modificato dal piano")
        repo_logs_dir = workspace / cfg.repo_agent_logs_dir / plan_folder_name(plan)
        repo_logs_dir.mkdir(parents=True, exist_ok=True)
        log_file = plan_log_path(plan)
        if log_file.exists():
            shutil.copy2(log_file, repo_logs_dir / log_file.name)
        report_hash = git.commit_step(commit_message(plan.commit_prefix, "final report", plan.commit_suffix))
        log(f"Report finale committato: {report_hash or 'nessuna modifica'}")
        if plan.push_final:
            log(f"Push del work branch '{work_branch}'")
            git.push(work_branch)
        else:
            log("Push finale non richiesto")
