"""Log applicativo (application.log) e log di ogni piano (<LOGS_PATH>/<cartella piano>/<plan_id>.log)."""

import logging
from pathlib import Path

from python.config import settings
from python.database import utcnow
from python.text_utils import slugify

_configured = False


def setup_logging() -> None:
    """Configura il log applicativo: va chiamato dai punti di avvio (web, worker), non agli import."""
    global _configured
    if _configured:
        return
    logs_path = settings().logs_path
    logs_path.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(logs_path / "application.log"), logging.StreamHandler()],
    )
    _configured = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def plan_folder_name(plan) -> str:
    """Nome della cartella dei log del piano: "<id>-<titolo>" (come nelle versioni precedenti)."""
    return f"{plan.id}-{slugify(plan.title, 'senza-titolo')}"


def plan_logs_dir(plan) -> Path:
    return settings().logs_path / plan_folder_name(plan)


def plan_log_path(plan) -> Path:
    """File di log del piano: lo stesso percorso per chi scrive (orchestrator) e chi legge (web)."""
    return plan_logs_dir(plan) / f"{plan.id}.log"


def read_plan_log(plan, max_bytes: int = 200_000) -> str:
    """Ultima parte del log del piano (la pagina web non carica file enormi)."""
    path = plan_log_path(plan)
    if not path.exists():
        return ""
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - max_bytes))
        data = f.read().decode("utf-8", errors="replace")
    return data if size <= max_bytes else "[...]\n" + data.split("\n", 1)[-1]


class PlanLogger:
    """Scrive nel log del piano e nel log applicativo; si usa come funzione: log("messaggio")."""

    def __init__(self, plan):
        self.plan_id = plan.id
        self.path = plan_log_path(plan)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._logger = get_logger("plan")

    def __call__(self, message: str) -> None:
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"[{utcnow().isoformat()}] {message}\n")
        self._logger.info("[%s] %s", self.plan_id, message)


def plan_summary(plan, tasks) -> str:
    lines = [
        "=== DETTAGLI DEL PIANO ===",
        f"ID: {plan.id}",
        f"Titolo: {plan.title}",
        f"Repository: {plan.repo_url}",
        f"Main branch: {plan.branch} | Work branch: {plan.work_branch}",
        f"Cartella base: {plan.base_dir}",
        f"Commit: prefisso '{plan.commit_prefix}' suffisso '{plan.commit_suffix}' | Push finale: {plan.push_final}",
        f"Cancella sorgente: {plan.clean_base_dir} | Attesa tra task: {plan.task_delay_seconds}s",
        f"Validazione: {plan.validation_command or '-'} (max tentativi di correzione: {plan.max_fix_attempts})",
        f"Messaggio comune: {plan.common_message or '-'}",
        f"=== TASK ({len(tasks)}) ===",
    ]
    for t in tasks:
        lines += [
            f"  - Step {t.step_order} (ID {t.id}) agente {t.agent}, modello {t.model}, commit: {t.commit_after_task}",
            f"    Messaggio di commit: {t.commit_msg}",
            f"    Prompt: {t.prompt}",
        ]
    return "\n".join(lines)
