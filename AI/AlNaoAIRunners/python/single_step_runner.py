"""Esecuzione di un singolo task: CLI dell'agente, validazione con correzioni, rate limit, stop.

Esiti (restituiti all'orchestrator):
- COMPLETED: CLI terminata con successo e validazione (se configurata) superata;
- FAILED: CLI in errore o in timeout, risposta STOP_FAILURE, validazione fallita dopo i tentativi;
- WAITING_CREDITS: rate limit; il task ha retry_at per il nuovo tentativo automatico (il worker
  non resta fermo in attesa) oppure, finiti i tentativi, aspetta "Continua" dalla pagina web;
- SKIPPED: l'utente ha premuto "Salta" durante l'esecuzione;
- STOPPED: l'utente ha fermato il piano; il task torna PENDING e verrà rieseguito alla ripresa.
"""

from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

from python.agent_builder import AgentContextBuilder
from python.config import settings
from python.database import (
    COMPLETED,
    FAILED,
    PENDING,
    SKIPPED,
    STOPPED,
    WAITING_CREDITS,
    Log,
    Plan,
    Task,
    db_session,
    utcnow,
)
from python.logger import plan_folder_name, plan_logs_dir
from python.process import run_process, wrap_command
from python.providers.cli_provider_factory import CLIProviderFactory
from python.text_utils import slugify, tail

RESUME_PROMPT = (
    "Continua il task da dove eri rimasto: l'interruzione era dovuta al limite di utilizzo, ora puoi proseguire."
)


class SingleStepRunner:
    def __init__(
        self,
        plan: Plan,
        workspace_dir: Path | str,
        log_cb: Callable[[str], None],
        builder: AgentContextBuilder | None = None,
        provider_factory=CLIProviderFactory.get_provider,
    ):
        self.plan = plan
        self.workspace_dir = Path(workspace_dir)
        self.log_cb = log_cb
        self.builder = builder or AgentContextBuilder()
        self.provider_factory = provider_factory
        self.plan_folder = plan_folder_name(plan)
        self.local_logs_dir = plan_logs_dir(plan)
        self.repo_logs_dir = self.workspace_dir / settings().repo_agent_logs_dir / self.plan_folder

    # ---------- controllo dall'interfaccia web ----------

    def cancel_state(self, task_id: int) -> str | None:
        """'stop' se il piano va fermato, 'skip' se il task va saltato, altrimenti None.

        Legge le colonne direttamente (non gli oggetti in sessione), così vede le modifiche
        fatte dal processo web.
        """
        if db_session.query(Plan.stop_requested).filter(Plan.id == self.plan.id).scalar():
            return "stop"
        if db_session.query(Task.cancel_requested).filter(Task.id == task_id).scalar():
            return "skip"
        return None

    # ---------- esecuzione ----------

    def run_task(self, task: Task) -> str:
        cfg = settings()
        log = self.log_cb
        log(f"---------- Task {task.step_order} (ID {task.id}): agente {task.agent}, modello {task.model}")
        task.started_at = task.started_at or utcnow()
        task.error_message = None
        task.retry_at = None
        db_session.commit()

        try:
            provider = self.provider_factory(task.model)
        except ValueError as e:
            return self._finish(task, FAILED, str(e), "", [])

        task_prompt = task.prompt
        if self.plan.common_message:
            task_prompt = f"{task_prompt}\n\n{self.plan.common_message}"
        base_prompt = self.builder.build_prompt(task.agent, task_prompt, self.repo_logs_dir, self.workspace_dir)

        # ripresa dopo il rate limit: con Claude si continua la stessa sessione (--resume)
        resume_id = None
        if provider.supports_resume and cfg.claude_resume_session and task.waiting_retries and task.session_id:
            resume_id = task.session_id
        prompt = RESUME_PROMPT if resume_id else base_prompt

        validation = (self.plan.validation_command or "").strip()
        max_fix = self.plan.max_fix_attempts if self.plan.max_fix_attempts is not None else cfg.max_fix_attempts
        fix_attempt = 0
        report: list[str] = []

        while True:
            task.attempts = (task.attempts or 0) + 1
            # nessuna transazione aperta mentre la CLI lavora: il web deve poter scrivere (stop, salta)
            db_session.commit()
            if resume_id:
                log(f"Ripresa della sessione {resume_id}")
            result = provider.execute(
                prompt,
                log,
                cwd=str(self.workspace_dir),
                timeout_seconds=cfg.cli_timeout_minutes * 60,
                should_cancel=lambda: self.cancel_state(task.id) is not None,
                resume_session_id=resume_id,
            )
            task.exit_code = result.code
            if result.session_id:
                task.session_id = result.session_id
            if result.cost_usd:
                task.cost_usd = round((task.cost_usd or 0) + float(result.cost_usd), 6)
            output = result.text or result.stdout
            self._record(task, "cli", provider.label(), result.code, result.duration_seconds, output, result.stderr)
            report.append(
                f"### Tentativo {task.attempts} ({provider.label()}, exit {result.code}, "
                f"{result.duration_seconds:.1f}s)\n{output}"
            )
            if result.stderr.strip():
                report.append(f"STDERR:\n{tail(result.stderr, 50)}")

            if result.cancelled:
                return self._cancelled(task, base_prompt, report)
            if provider.is_rate_limited(result):
                return self._waiting_credits(task, base_prompt, report)
            if resume_id and result.failed:
                log("La ripresa della sessione non è riuscita: riprovo con il prompt completo")
                resume_id, prompt = None, base_prompt
                continue
            if result.timed_out:
                error = f"Timeout: CLI fermata dopo {cfg.cli_timeout_minutes} minuti"
                return self._finish(task, FAILED, error, base_prompt, report)
            if result.failed:
                detail = tail(result.stderr.strip() or output, 20)
                error = f"La CLI è terminata con errore (exit {result.code}): {detail}"
                return self._finish(task, FAILED, error, base_prompt, report)
            if "STOP_FAILURE" in output:
                return self._finish(task, FAILED, "L'agente ha risposto STOP_FAILURE", base_prompt, report)
            if not validation:
                return self._finish(task, COMPLETED, None, base_prompt, report)

            ok, validation_output = self._validate(task, validation)
            report.append(f"### Validazione: {'superata' if ok else 'fallita'}\n$ {validation}\n{tail(validation_output, 100)}")
            if self.cancel_state(task.id):
                return self._cancelled(task, base_prompt, report)
            if ok:
                return self._finish(task, COMPLETED, None, base_prompt, report)
            fix_attempt += 1
            if fix_attempt > max_fix:
                return self._finish(
                    task, FAILED, f"Validazione fallita dopo {max_fix} tentativi di correzione", base_prompt, report
                )
            log(f"Validazione fallita: tentativo di correzione {fix_attempt} di {max_fix}")
            prompt = self.builder.fix_prompt(base_prompt, fix_attempt, max_fix, validation, tail(validation_output, 100))
            resume_id = None

    def _validate(self, task: Task, command: str) -> tuple[bool, str]:
        """Comando di validazione del piano (test/build) eseguito nel workspace."""
        cfg = settings()
        self.log_cb(f"VALIDAZIONE: {command}")
        cwd = str(self.workspace_dir)
        if cfg.cli_wrapper:
            result = run_process(
                wrap_command(["sh", "-c", command], cwd),
                cwd=cwd,
                timeout_seconds=cfg.validation_timeout_minutes * 60,
                should_cancel=lambda: self.cancel_state(task.id) is not None,
            )
        else:
            result = run_process(
                command,
                cwd=cwd,
                shell=True,
                timeout_seconds=cfg.validation_timeout_minutes * 60,
                should_cancel=lambda: self.cancel_state(task.id) is not None,
            )
        output = f"{result.stdout}\n{result.stderr}".strip()
        self._record(task, "validation", command, result.code, result.duration_seconds, result.stdout, result.stderr)
        ok = result.code == 0 and not result.timed_out and not result.cancelled
        self.log_cb(f"VALIDAZIONE {'superata' if ok else 'fallita'} (exit {result.code})")
        return ok, output

    # ---------- esiti ----------

    def _cancelled(self, task: Task, prompt: str, report: list[str]) -> str:
        if self.cancel_state(task.id) == "stop":
            self.log_cb("Piano fermato dall'utente: il task tornerà in coda alla ripresa")
            return self._finish(task, STOPPED, "Fermato dall'utente", prompt, report)
        self.log_cb("Task saltato dall'utente: le eventuali modifiche parziali restano nel workspace")
        return self._finish(task, SKIPPED, "Saltato dall'utente durante l'esecuzione", prompt, report)

    def _waiting_credits(self, task: Task, prompt: str, report: list[str]) -> str:
        cfg = settings()
        task.waiting_retries = (task.waiting_retries or 0) + 1
        if task.waiting_retries <= cfg.waiting_credits_max_retries:
            delay = cfg.waiting_credits_delay_minutes * task.waiting_retries
            task.retry_at = utcnow() + timedelta(minutes=delay)
            self.log_cb(
                f"RATE LIMIT (tentativo automatico {task.waiting_retries} di {cfg.waiting_credits_max_retries}): "
                f"riprovo tra {delay} minuti, alle {task.retry_at:%Y-%m-%d %H:%M} UTC"
            )
        else:
            task.retry_at = None
            self.log_cb("RATE LIMIT: finiti i tentativi automatici, il task aspetta 'Continua' dalla pagina web")
        return self._finish(task, WAITING_CREDITS, "Rate limit o crediti esauriti", prompt, report)

    def _finish(self, task: Task, status: str, error: str | None, prompt: str, report: list[str]) -> str:
        # un task di un piano fermato torna in coda; gli altri esiti restano sul task
        task.status = PENDING if status == STOPPED else status
        task.error_message = error
        if status in (COMPLETED, FAILED, SKIPPED):
            task.finished_at = utcnow()
        self._write_reports(task, prompt, report, status)
        db_session.commit()
        self.log_cb(f"Task {task.step_order}: {status}" + (f" - {error}" if error else ""))
        return status

    def _record(self, task: Task, kind: str, command: str, code: int, duration: float, stdout: str, stderr: str) -> None:
        content = tail(stdout, 200)
        if stderr and stderr.strip():
            content += f"\n--- stderr ---\n{tail(stderr, 100)}"
        db_session.add(
            Log(
                task_id=task.id,
                kind=kind,
                command=command,
                exit_code=code,
                duration_seconds=duration,
                log_content=content or "(nessun output)",
            )
        )
        db_session.commit()

    def _write_reports(self, task: Task, prompt: str, report: list[str], status: str) -> None:
        """Report Markdown del task: copia locale e copia nel repository (contesto dei task successivi)."""
        duration = ""
        if task.started_at:
            end = task.finished_at or utcnow()
            duration = f"{(end - task.started_at).total_seconds():.0f} secondi"
        content = "\n".join(
            [
                f"# Task {task.step_order} del piano {self.plan.title or self.plan.id}",
                f"AlNaoAIRunner, eseguito il {utcnow():%d/%m/%Y %H:%M:%S} UTC",
                f"- Modello: {task.model} - Agente: {task.agent}",
                f"- Messaggio di commit: {task.commit_msg}",
                f"- Esito: {status}" + (f" ({task.error_message})" if task.error_message else ""),
                f"- Tentativi: {task.attempts} - Durata: {duration or '-'}"
                + (f" - Costo: {task.cost_usd} USD" if task.cost_usd else ""),
                "",
                "## Prompt",
                prompt,
                "",
                "## Esecuzione",
                "\n\n".join(report) or "(nessuna esecuzione)",
                "",
            ]
        )
        slug_commit = slugify(task.commit_msg, "task")
        slug_model = slugify(task.model.split(":")[-1], "model")
        self.local_logs_dir.mkdir(parents=True, exist_ok=True)
        (self.local_logs_dir / f"task{task.id}-{slug_commit}-{slug_model}.md").write_text(content, encoding="utf-8")
        if self.workspace_dir.is_dir():
            self.repo_logs_dir.mkdir(parents=True, exist_ok=True)
            (self.repo_logs_dir / f"task{task.step_order}-{slug_commit}.md").write_text(content, encoding="utf-8")
