"""Interfaccia web di AlNaoAIRunners (Flask): creazione, modifica e controllo dei piani.

Avvio:  python app.py          (http://127.0.0.1:5000)
Il worker che esegue i piani è un processo separato:  python -m python.worker
(oppure RUN_WORKER_IN_WEB=true per avviarlo dentro il processo web).
"""

import hmac
import os
import secrets
import uuid
from datetime import datetime, timedelta

from flask import (
    Flask,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from python.agent_builder import AgentContextBuilder
from python.config import available_models, settings
from python.database import (
    COMPLETED,
    FAILED,
    PENDING,
    RUNNING,
    SKIPPED,
    STOPPED,
    WAITING_CREDITS,
    Log,
    Plan,
    Task,
    db_session,
    utcnow,
)
from python.git_manager import normalize_repo_url
from python.logger import read_plan_log, setup_logging
from python.migrations import upgrade_db
from python.providers.cli_provider_factory import CLIProviderFactory
from python.security import UnsafePathError, resolve_base_dir
from python.worker import start_in_background, worker_is_running

STATUS_BADGES = {
    PENDING: "bg-secondary",
    RUNNING: "bg-info text-dark",
    COMPLETED: "bg-success",
    FAILED: "bg-danger",
    WAITING_CREDITS: "bg-warning text-dark",
    STOPPED: "bg-dark border border-secondary",
    SKIPPED: "bg-dark border border-secondary text-muted",
}


# ---------- funzioni del form ----------


def _int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def default_plan_data() -> dict:
    cfg = settings()
    return {
        "title": "",
        "branch": cfg.repo_branch,
        "work_branch": cfg.work_branch,
        "base_dir": str(cfg.base_workspace_dir),
        "repo_url": cfg.repo_url,
        "commit_prefix": "alnao-ai-runner",
        "commit_suffix": " - alnao-ai-runner",
        "push_final": False,
        "clean_base_dir": False,
        "common_message": "",
        "task_delay_seconds": cfg.task_delay_seconds,
        "validation_command": "",
        "max_fix_attempts": cfg.max_fix_attempts,
        "schedule_utc": "",
    }


def plan_to_data(plan: Plan, keep_schedule: bool = True) -> dict:
    data = default_plan_data()
    for key in data:
        if hasattr(plan, key) and getattr(plan, key) is not None:
            data[key] = getattr(plan, key)
    data["schedule_utc"] = plan.schedule_time.isoformat() if keep_schedule and plan.schedule_time else ""
    return data


def task_to_data(task: Task) -> dict:
    return {
        "agent": task.agent,
        "model": task.model,
        "prompt": task.prompt,
        "commit_msg": task.commit_msg or "",
        "commit_after_task": bool(task.commit_after_task),
    }


def parse_plan_form(form) -> tuple[dict, list[dict], list[str]]:
    """Legge il form del piano; restituisce dati, task ed errori di validazione."""
    errors = []
    data = {
        "title": form.get("title", "").strip(),
        "branch": form.get("branch", "").strip(),
        "work_branch": form.get("work_branch", "").strip(),
        "base_dir": form.get("base_dir", "").strip(),
        "repo_url": form.get("repo_url", "").strip(),
        "commit_prefix": form.get("commit_prefix", "").strip(),
        "commit_suffix": form.get("commit_suffix", ""),
        "push_final": form.get("push_final") == "yes",
        "clean_base_dir": form.get("clean_base_dir") == "yes",
        "common_message": form.get("common_message", "").strip(),
        "task_delay_seconds": max(0, _int(form.get("task_delay_seconds"), settings().task_delay_seconds)),
        "validation_command": form.get("validation_command", "").strip(),
        "max_fix_attempts": max(0, _int(form.get("max_fix_attempts"), settings().max_fix_attempts)),
    }
    # l'orario arriva nell'ora locale del browser; tz_offset = Date.getTimezoneOffset() in minuti
    try:
        raw = form.get("schedule_time", "").strip()
        schedule = datetime.fromisoformat(raw) + timedelta(minutes=_int(form.get("tz_offset"), 0)) if raw else utcnow()
    except ValueError:
        schedule = utcnow()
        errors.append("Orario di avvio non valido")
    data["schedule_time"] = schedule
    data["schedule_utc"] = schedule.isoformat()

    if not data["branch"]:
        errors.append("Il main branch è obbligatorio")
    if not (data["repo_url"] or settings().repo_url):
        errors.append("Indica l'URL del repository (o REPO_URL nel .env)")
    elif data["repo_url"]:
        try:
            data["repo_url"] = normalize_repo_url(data["repo_url"])
        except ValueError as e:
            errors.append(str(e))
    try:
        data["base_dir"] = str(resolve_base_dir(data["base_dir"]))
    except UnsafePathError as e:
        errors.append(str(e))

    indexes = sorted({int(k.split("_", 1)[1]) for k in form if k.startswith("prompt_") and k.split("_", 1)[1].isdigit()})
    tasks = []
    for i in indexes:
        prompt = form.get(f"prompt_{i}", "").strip()
        if not prompt:
            continue  # i task vuoti vengono ignorati
        task = {
            "agent": form.get(f"agent_{i}") or "DefaultAgent",
            "model": form.get(f"model_{i}") or "claude",
            "prompt": prompt,
            "commit_msg": form.get(f"commit_msg_{i}", "").strip(),
            "commit_after_task": form.get(f"commit_after_task_{i}", "yes") == "yes",
        }
        try:
            CLIProviderFactory.get_provider(task["model"])
        except ValueError as e:
            errors.append(f"Task {len(tasks) + 1}: {e}")
        tasks.append(task)
    if not tasks:
        errors.append("Inserisci almeno un task con il prompt")
    if len(tasks) > settings().max_tasks_per_plan:
        errors.append(f"Troppi task: il massimo è {settings().max_tasks_per_plan} (MAX_TASKS_PER_PLAN)")
    return data, tasks, errors


def save_plan(plan: Plan, data: dict, tasks: list[dict]) -> None:
    for key in (
        "title", "branch", "work_branch", "base_dir", "repo_url", "commit_prefix", "commit_suffix",
        "push_final", "clean_base_dir", "common_message", "task_delay_seconds", "validation_command",
        "max_fix_attempts", "schedule_time",
    ):
        setattr(plan, key, data[key] if data[key] != "" else None)
    plan.status = PENDING
    plan.stop_requested = False
    plan.error_message = None
    db_session.query(Task).filter_by(plan_id=plan.id).delete()
    for order, task in enumerate(tasks, start=1):
        db_session.add(Task(plan_id=plan.id, step_order=order, status=PENDING, **task))


def is_editable(plan: Plan, tasks: list[Task]) -> bool:
    """Modificabile solo se non è mai partito nessun task (altrimenti si usa "Modifica come nuovo").

    Anche FAILED: un piano fallito prima del primo task (es. URL sbagliato al clone) si corregge e riparte.
    """
    return plan.status in (PENDING, STOPPED, FAILED) and all(t.status == PENDING and not t.started_at for t in tasks)


def reset_task(task: Task) -> None:
    task.status = PENDING
    task.waiting_retries = 0
    task.retry_at = None
    task.cancel_requested = False
    task.error_message = None


# ---------- applicazione ----------


def create_app(run_startup: bool = False) -> Flask:
    cfg = settings()
    app = Flask(__name__)
    app.secret_key = cfg.secret_key or secrets.token_hex(32)
    builder = AgentContextBuilder()

    if run_startup:
        setup_logging()
        upgrade_db()
        if cfg.run_worker_in_web:
            start_in_background()

    @app.teardown_appcontext
    def remove_session(_exc=None):
        db_session.remove()

    def csrf_token() -> str:
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    app.jinja_env.globals.update(csrf_token=csrf_token, status_badges=STATUS_BADGES)

    @app.template_filter("iso")
    def iso(value):
        return value.isoformat() if value else ""

    @app.template_filter("duration")
    def duration(task):
        if not task.started_at:
            return "-"
        seconds = int(((task.finished_at or utcnow()) - task.started_at).total_seconds())
        return f"{seconds // 60}m {seconds % 60:02d}s"

    @app.before_request
    def protect():
        current = settings()
        # autenticazione Basic opzionale (WEB_USERNAME e WEB_PASSWORD nel .env)
        if current.web_username and current.web_password:
            auth = request.authorization
            valid = (
                auth is not None
                and hmac.compare_digest(auth.username or "", current.web_username)
                and hmac.compare_digest(auth.password or "", current.web_password)
            )
            if not valid:
                return Response("Autenticazione richiesta", 401, {"WWW-Authenticate": 'Basic realm="AlNaoAIRunners"'})
        # CSRF: ogni POST deve avere il token della sessione
        if request.method == "POST":
            token = session.get("csrf_token")
            if not token or not hmac.compare_digest(token, request.form.get("csrf_token", "")):
                abort(400, "Token CSRF mancante o non valido: ricarica la pagina")
        return None

    def render_form(data, tasks, errors=(), edit_plan=None, status=200):
        return (
            render_template(
                "create_plan.html",
                plan_data=data,
                tasks_data=tasks or [None],
                errors=errors,
                edit_plan=edit_plan,
                agents=builder.available_agents(),
                available_models=available_models(),
                max_tasks=settings().max_tasks_per_plan,
                allowed_root=str(settings().allowed_workspace_root),
            ),
            status,
        )

    @app.get("/")
    def index():
        plans = db_session.query(Plan).order_by(Plan.created_at.desc()).all()
        return render_template("index.html", plans=plans, worker_running=worker_is_running())

    @app.route("/plan/new", methods=["GET", "POST"])
    def create_plan():
        if request.method == "POST":
            data, tasks, errors = parse_plan_form(request.form)
            if errors:
                return render_form(data, tasks, errors, status=400)
            plan = Plan(id=f"plan-{uuid.uuid4().hex[:8]}", created_at=utcnow())
            db_session.add(plan)
            save_plan(plan, data, tasks)
            db_session.commit()
            flash(f"Piano {plan.id} creato", "success")
            return redirect(url_for("plan_detail", plan_id=plan.id))

        clone_from = request.args.get("clone_from")
        source = db_session.get(Plan, clone_from) if clone_from else None
        if source:
            tasks = db_session.query(Task).filter_by(plan_id=source.id).order_by(Task.step_order).all()
            return render_form(plan_to_data(source), [task_to_data(t) for t in tasks])
        return render_form(default_plan_data(), [])

    @app.route("/plan/<plan_id>/edit", methods=["GET", "POST"])
    def edit_plan(plan_id):
        plan = db_session.get(Plan, plan_id) or abort(404)
        tasks = db_session.query(Task).filter_by(plan_id=plan.id).order_by(Task.step_order).all()
        if not is_editable(plan, tasks):
            flash("Il piano è già partito: usa 'Modifica come nuovo'", "warning")
            return redirect(url_for("plan_detail", plan_id=plan.id))
        if request.method == "POST":
            data, new_tasks, errors = parse_plan_form(request.form)
            if errors:
                return render_form(data, new_tasks, errors, edit_plan=plan, status=400)
            save_plan(plan, data, new_tasks)
            db_session.commit()
            flash("Piano aggiornato", "success")
            return redirect(url_for("plan_detail", plan_id=plan.id))
        return render_form(plan_to_data(plan), [task_to_data(t) for t in tasks], edit_plan=plan)

    def plan_view_data(plan: Plan):
        tasks = db_session.query(Task).filter_by(plan_id=plan.id).order_by(Task.step_order).all()
        logs = {}
        if tasks:
            for row in db_session.query(Log).filter(Log.task_id.in_([t.id for t in tasks])).order_by(Log.id):
                logs.setdefault(row.task_id, []).append(row)
        return tasks, logs

    @app.get("/plan/<plan_id>")
    def plan_detail(plan_id):
        plan = db_session.get(Plan, plan_id) or abort(404)
        tasks, logs = plan_view_data(plan)
        return render_template(
            "plan.html",
            plan=plan,
            tasks=tasks,
            task_logs=logs,
            worker_log=read_plan_log(plan),
            editable=is_editable(plan, tasks),
            worker_running=worker_is_running(),
            total_cost=round(sum(t.cost_usd or 0 for t in tasks), 4),
        )

    @app.get("/api/plan/<plan_id>")
    def plan_api(plan_id):
        plan = db_session.get(Plan, plan_id) or abort(404)
        tasks, _ = plan_view_data(plan)
        return jsonify(
            {
                "id": plan.id,
                "status": plan.status,
                "stop_requested": bool(plan.stop_requested),
                "error_message": plan.error_message,
                "tasks": [
                    {
                        "id": t.id,
                        "step": t.step_order,
                        "status": t.status,
                        "attempts": t.attempts,
                        "cost_usd": t.cost_usd,
                        "retry_at": t.retry_at.isoformat() if t.retry_at else None,
                        "cancel_requested": bool(t.cancel_requested),
                        "error_message": t.error_message,
                    }
                    for t in tasks
                ],
                "log": read_plan_log(plan),
            }
        )

    @app.post("/plan/<plan_id>/action")
    def plan_action(plan_id):
        plan = db_session.get(Plan, plan_id) or abort(404)
        action = request.form.get("action")
        tasks = db_session.query(Task).filter_by(plan_id=plan.id).all()

        if action == "run_now" and plan.status in (PENDING, STOPPED, FAILED, WAITING_CREDITS):
            for task in tasks:
                if task.status in (FAILED, WAITING_CREDITS, RUNNING):
                    reset_task(task)
            plan.status = PENDING
            plan.stop_requested = False
            plan.error_message = None
            plan.schedule_time = utcnow()
            flash("Piano in coda: il worker lo avvia al prossimo controllo", "success")
        elif action == "stop" and plan.status == RUNNING:
            plan.stop_requested = True
            flash("Stop richiesto: il task in corso viene fermato entro pochi secondi", "warning")
        elif action == "stop" and plan.status in (PENDING, WAITING_CREDITS):
            plan.status = STOPPED
            plan.error_message = "Fermato dall'utente"
            flash("Piano fermato", "warning")
        elif action == "delete" and plan.status != RUNNING:
            task_ids = [t.id for t in tasks]
            if task_ids:
                db_session.query(Log).filter(Log.task_id.in_(task_ids)).delete(synchronize_session=False)
            db_session.query(Task).filter_by(plan_id=plan.id).delete()
            db_session.delete(plan)
            db_session.commit()
            flash(f"Piano {plan_id} eliminato (i file di log restano su disco)", "success")
            return redirect(url_for("index"))
        else:
            flash(f"Azione '{action}' non disponibile con il piano in stato {plan.status}", "danger")
        db_session.commit()
        return redirect(url_for("plan_detail", plan_id=plan.id))

    @app.post("/task/<int:task_id>/action")
    def task_action(task_id):
        task = db_session.get(Task, task_id) or abort(404)
        plan = db_session.get(Plan, task.plan_id)
        action = request.form.get("action")

        if action == "continue" and task.status == WAITING_CREDITS:
            reset_task(task)
            if plan.status in (WAITING_CREDITS, STOPPED, FAILED):
                plan.status = PENDING
                plan.stop_requested = False
                plan.schedule_time = min(plan.schedule_time, utcnow())
            flash(f"Task {task.step_order}: ripresa al prossimo controllo del worker", "success")
        elif action == "skip" and task.status == RUNNING:
            task.cancel_requested = True
            flash(f"Task {task.step_order}: viene fermato e saltato entro pochi secondi", "warning")
        elif action == "skip" and task.status in (PENDING, WAITING_CREDITS, FAILED):
            task.status = SKIPPED
            task.retry_at = None
            if plan.status == WAITING_CREDITS:
                plan.status = PENDING  # il piano prosegue con i task successivi
            flash(f"Task {task.step_order} saltato", "success")
        elif action == "retry" and task.status in (FAILED, SKIPPED):
            reset_task(task)
            flash(f"Task {task.step_order} di nuovo in coda: premi 'Riprendi' sul piano per eseguirlo", "success")
        else:
            flash(f"Azione '{action}' non disponibile con il task in stato {task.status}", "danger")
        db_session.commit()
        return redirect(url_for("plan_detail", plan_id=task.plan_id))

    return app


# "python app.py" e "flask run" eseguono l'avvio completo (log, migrazioni, worker opzionale);
# un semplice import (test) no
app = create_app(run_startup=__name__ == "__main__" or os.getenv("FLASK_RUN_FROM_CLI") == "true")

if __name__ == "__main__":
    cfg = settings()
    app.run(host=cfg.web_host, port=cfg.web_port, debug=cfg.flask_debug, use_reloader=False)
