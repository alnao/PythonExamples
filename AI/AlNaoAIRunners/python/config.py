"""Configurazione centrale di AlNaoAIRunners.

Il file .env del progetto viene caricato qui, all'import di questo modulo: ogni altro modulo
legge le impostazioni tramite settings(), quindi nessuna variabile viene letta prima del .env
(prima DB_PATH e LOGS_PATH venivano letti negli import, quando il .env non era ancora caricato).

Le impostazioni sono rilette dall'ambiente a ogni chiamata di settings(): i test possono
cambiarle con monkeypatch.setenv senza ricaricare i moduli.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent

# .env del progetto, indipendente dalla cartella da cui si avvia l'applicazione;
# le variabili già presenti nell'ambiente hanno la precedenza
load_dotenv(PROJECT_DIR / ".env")

DEFAULT_CLAUDE_DISALLOWED_TOOLS = (
    "Bash(git commit:*),Bash(git push:*),Bash(git pull:*),Bash(git merge:*),"
    "Bash(git rebase:*),Bash(git reset:*),Bash(git checkout:*),Bash(git switch:*)"
)


def _str(name: str, default: str = "") -> str:
    """Valore della variabile; assente o vuota (es. "REPO_BRANCH=" nel .env) = default."""
    value = (os.getenv(name) or "").strip()
    return value or default


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _float(name: str) -> float | None:
    try:
        return float(_str(name)) if _str(name) else None
    except ValueError:
        return None


def _list(name: str, default: str = "") -> list[str]:
    """Lista separata da virgole; "none" = lista vuota."""
    value = _str(name, default)
    if value.lower() == "none":
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "si", "sì", "on")


def project_path(value: str) -> Path:
    """Percorso dal .env: i percorsi relativi sono relativi alla cartella del progetto."""
    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_DIR / path


@dataclass(frozen=True)
class Settings:
    # percorsi
    db_path: Path
    logs_path: Path
    base_workspace_dir: Path
    allowed_workspace_root: Path
    agents_dir: Path
    # repository
    repo_url: str
    repo_branch: str
    work_branch: str
    repo_workspace_dir_name: str
    repo_agent_logs_dir: str
    git_ssh_key_path: str
    git_user_name: str
    git_user_email: str
    # esecuzione
    task_delay_seconds: int
    max_fix_attempts: int
    max_tasks_per_plan: int
    cli_timeout_minutes: int
    validation_timeout_minutes: int
    waiting_credits_delay_minutes: int
    waiting_credits_max_retries: int
    cli_wrapper: str
    enable_fake_provider: bool
    # claude
    claude_permission_mode: str
    claude_allowed_tools: str
    claude_disallowed_tools: str
    claude_resume_session: bool
    # provider via API (claude-sdk:, gemini-api:)
    agent_max_turns: int
    agent_command_timeout_seconds: int
    claude_sdk_setting_sources: list[str]
    claude_sdk_max_budget_usd: float | None
    gemini_api_key: str
    gemini_request_timeout_seconds: int
    # worker
    worker_poll_seconds: int
    run_worker_in_web: bool
    auto_shutdown: bool
    shutdown_command: str
    # web
    web_host: str
    web_port: int
    flask_debug: bool
    web_username: str
    web_password: str
    secret_key: str


def settings() -> Settings:
    base_workspace_dir = project_path(_str("BASE_WORKSPACE_DIR", ".AlNaoAgent/workspaces"))
    allowed_root = _str("ALLOWED_WORKSPACE_ROOT")
    return Settings(
        db_path=project_path(_str("DB_PATH", "alnaoagents.db")),
        logs_path=project_path(_str("LOGS_PATH", ".AlNaoAgent/logs")),
        base_workspace_dir=base_workspace_dir,
        allowed_workspace_root=project_path(allowed_root) if allowed_root else base_workspace_dir,
        agents_dir=project_path(_str("AGENTS_DIR", "agents")),
        repo_url=_str("REPO_URL"),
        repo_branch=_str("REPO_BRANCH", "main"),
        work_branch=_str("WORK_BRANCH", "alnao-ai-agent"),
        repo_workspace_dir_name=_str("REPO_WORKSPACE_DIR_NAME", "workspace"),
        repo_agent_logs_dir=_str("REPO_AGENT_LOGS_DIR", ".alNaoAgentLogs"),
        git_ssh_key_path=_str("GIT_SSH_KEY_PATH"),
        git_user_name=_str("GIT_USER_NAME", "AlNao Agent"),
        git_user_email=_str("GIT_USER_EMAIL", "agent@alnao.com"),
        task_delay_seconds=_int("TASK_DELAY_SECONDS", 30),
        max_fix_attempts=_int("MAX_FIX_ATTEMPTS", 3),
        max_tasks_per_plan=_int("MAX_TASKS_PER_PLAN", 30),
        cli_timeout_minutes=_int("CLI_TIMEOUT_MINUTES", 60),
        validation_timeout_minutes=_int("VALIDATION_TIMEOUT_MINUTES", 15),
        waiting_credits_delay_minutes=_int("WAITING_CREDITS_DELAY_MINUTES", 5),
        waiting_credits_max_retries=_int("WAITING_CREDITS_MAX_RETRIES", 10),
        cli_wrapper=_str("CLI_WRAPPER"),
        enable_fake_provider=_bool("ENABLE_FAKE_PROVIDER", False),
        claude_permission_mode=_str("CLAUDE_PERMISSION_MODE", "acceptEdits"),
        claude_allowed_tools=_str("CLAUDE_ALLOWED_TOOLS"),
        # "none" = nessun divieto
        claude_disallowed_tools=""
        if _str("CLAUDE_DISALLOWED_TOOLS").lower() == "none"
        else _str("CLAUDE_DISALLOWED_TOOLS", DEFAULT_CLAUDE_DISALLOWED_TOOLS),
        claude_resume_session=_bool("CLAUDE_RESUME_SESSION", True),
        agent_max_turns=_int("AGENT_MAX_TURNS", 60),
        agent_command_timeout_seconds=_int("AGENT_COMMAND_TIMEOUT_SECONDS", 300),
        # "project" = CLAUDE.md e .claude/settings.json del repository, non le impostazioni dell'utente
        claude_sdk_setting_sources=_list("CLAUDE_SDK_SETTING_SOURCES", "project"),
        claude_sdk_max_budget_usd=_float("CLAUDE_SDK_MAX_BUDGET_USD"),
        gemini_api_key=_str("GEMINI_API_KEY"),
        gemini_request_timeout_seconds=_int("GEMINI_REQUEST_TIMEOUT_SECONDS", 300),
        worker_poll_seconds=max(5, _int("WORKER_POLL_SECONDS", 60)),
        run_worker_in_web=_bool("RUN_WORKER_IN_WEB", False),
        auto_shutdown=_bool("AUTO_SHUTDOWN", False),
        shutdown_command=_str("SHUTDOWN_COMMAND"),
        web_host=_str("WEB_HOST", "127.0.0.1"),
        web_port=_int("WEB_PORT", 5000),
        flask_debug=_bool("FLASK_DEBUG", False),
        web_username=_str("WEB_USERNAME"),
        web_password=_str("WEB_PASSWORD"),
        secret_key=_str("SECRET_KEY"),
    )


def available_models() -> dict[str, dict[str, str]]:
    """Modelli per gruppo da MODELS_GROUPS e MODELS_<gruppo> (valore|etichetta separati da virgola)."""
    models: dict[str, dict[str, str]] = {}
    for group in _str("MODELS_GROUPS").split(","):
        group = group.strip()
        if not group:
            continue
        group_models = {}
        for item in _str(f"MODELS_{group}").split(","):
            if "|" in item:
                value, label = item.strip().split("|", 1)
                group_models[value.strip()] = label.strip()
        if group_models:
            models[group] = group_models
    if settings().enable_fake_provider:
        models["Fake (test senza AI)"] = {
            "fake:ok": "Fake - crea un file e termina",
            "fake:fail": "Fake - errore della CLI (exit 1)",
            "fake:stop-failure": "Fake - risponde STOP_FAILURE",
            "fake:rate-limit": "Fake - sempre rate limit",
            "fake:rate-limit-once": "Fake - rate limit solo al primo tentativo",
            "fake:fix-on-retry": "Fake - corregge al secondo tentativo",
            "fake:slow": "Fake - lento (per provare stop e timeout)",
        }
    return models
