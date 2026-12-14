"""Interfaccia web: creazione e modifica dei piani, controlli, CSRF, autenticazione, API."""

from datetime import datetime

import pytest
from conftest import tasks_of

import app as app_module
from python.database import FAILED, PENDING, RUNNING, SKIPPED, STOPPED, WAITING_CREDITS, Plan, Task, db_session
from python.logger import PlanLogger

TOKEN = "token-di-test"


@pytest.fixture
def client():
    app = app_module.create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        with test_client.session_transaction() as session:
            session["csrf_token"] = TOKEN
        yield test_client


def form(**extra):
    data = {
        "csrf_token": TOKEN,
        "title": "Piano dal web",
        "branch": "main",
        "work_branch": "lavoro",
        "base_dir": "",
        "repo_url": "git@github.com:x/y.git",
        "schedule_time": "2026-12-14T10:30",
        "tz_offset": "-60",  # browser in ora italiana (UTC+1)
        "prompt_1": "Primo task",
        "model_1": "fake:ok",
        "agent_1": "Coder",
        "commit_msg_1": "primo",
        "commit_after_task_1": "yes",
        "prompt_2": "",  # vuoto: ignorato
        "model_2": "fake:ok",
        "prompt_5": "Terzo nel form, secondo nel piano",
        "model_5": "claude:sonnet",
        "commit_after_task_5": "no",
    }
    data.update(extra)
    return data


def test_home_e_form(client):
    assert client.get("/").status_code == 200
    page = client.get("/plan/new").get_data(as_text=True)
    assert "Analyst" in page and "Documenter" in page  # agenti letti da agents/*.md
    assert "fake:fix-on-retry" in page


def test_crea_piano(client):
    response = client.post("/plan/new", data=form())
    assert response.status_code == 302
    plan = db_session.query(Plan).one()
    assert plan.schedule_time == datetime(2026, 12, 14, 9, 30)  # 10:30 italiane = 09:30 UTC
    tasks = tasks_of(plan)
    assert [(t.step_order, t.prompt, t.agent, t.commit_after_task) for t in tasks] == [
        (1, "Primo task", "Coder", True),
        (2, "Terzo nel form, secondo nel piano", "DefaultAgent", False),
    ]
    assert plan.status == PENDING


def test_csrf_obbligatorio(client):
    assert client.post("/plan/new", data=form(csrf_token="sbagliato")).status_code == 400
    assert db_session.query(Plan).count() == 0


def test_cartella_base_non_consentita(client):
    response = client.post("/plan/new", data=form(base_dir="/etc"))
    assert response.status_code == 400
    assert "ALLOWED_WORKSPACE_ROOT" in response.get_data(as_text=True)
    assert db_session.query(Plan).count() == 0


def test_url_repository(client):
    client.post("/plan/new", data=form(repo_url="gh repo clone alnao/AngularReactNodeExamples"))
    assert db_session.query(Plan).one().repo_url == "https://github.com/alnao/AngularReactNodeExamples.git"
    response = client.post("/plan/new", data=form(repo_url="alnao/AngularReactNodeExamples"))
    assert response.status_code == 400 and "URL del repository non valido" in response.get_data(as_text=True)


def test_modello_sconosciuto_e_nessun_task(client):
    response = client.post("/plan/new", data=form(model_1="openai:gpt", prompt_5=""))
    assert "sconosciuto" in response.get_data(as_text=True)
    response = client.post("/plan/new", data=form(prompt_1="", prompt_5=""))
    assert "almeno un task" in response.get_data(as_text=True)


def test_modifica_solo_se_non_partito(client, make_plan):
    plan = make_plan(models=("fake:ok",))
    assert client.get(f"/plan/{plan.id}/edit").status_code == 200
    assert client.post(f"/plan/{plan.id}/edit", data=form(title="Nuovo titolo")).status_code == 302
    plan = db_session.get(Plan, plan.id)
    assert plan.title == "Nuovo titolo" and len(tasks_of(plan)) == 2

    # fallito prima del primo task (es. al clone): si può correggere e torna PENDING
    plan.status = FAILED
    db_session.commit()
    assert client.post(f"/plan/{plan.id}/edit", data=form(repo_url="git@github.com:x/z.git")).status_code == 302
    plan = db_session.get(Plan, plan.id)
    assert plan.status == PENDING and plan.repo_url == "git@github.com:x/z.git"

    tasks_of(plan)[0].status = "COMPLETED"
    db_session.commit()
    response = client.get(f"/plan/{plan.id}/edit")
    assert response.status_code == 302  # già partito: "Modifica come nuovo"


def test_dettaglio_mostra_il_log_del_piano(client, make_plan):
    plan = make_plan()
    PlanLogger(plan)("riga di log scritta dall'orchestrator")
    page = client.get(f"/plan/{plan.id}").get_data(as_text=True)
    assert "riga di log scritta dall&#39;orchestrator" in page  # prima il pannello era sempre vuoto
    data = client.get(f"/api/plan/{plan.id}").get_json()
    assert data["status"] == PENDING and "riga di log" in data["log"]
    assert data["tasks"][0]["status"] == PENDING


def test_azioni_del_piano(client, make_plan):
    plan = make_plan(models=("fake:ok", "fake:ok"), status=FAILED)
    tasks_of(plan)[0].status = FAILED
    db_session.commit()
    client.post(f"/plan/{plan.id}/action", data={"csrf_token": TOKEN, "action": "run_now"})
    plan = db_session.get(Plan, plan.id)
    assert plan.status == PENDING and tasks_of(plan)[0].status == PENDING

    plan.status = RUNNING
    db_session.commit()
    client.post(f"/plan/{plan.id}/action", data={"csrf_token": TOKEN, "action": "stop"})
    assert db_session.get(Plan, plan.id).stop_requested is True
    client.post(f"/plan/{plan.id}/action", data={"csrf_token": TOKEN, "action": "delete"})
    assert db_session.get(Plan, plan.id) is not None  # in esecuzione: non si elimina

    plan = db_session.get(Plan, plan.id)
    plan.status = PENDING
    db_session.commit()
    client.post(f"/plan/{plan.id}/action", data={"csrf_token": TOKEN, "action": "stop"})
    assert db_session.get(Plan, plan.id).status == STOPPED
    client.post(f"/plan/{plan.id}/action", data={"csrf_token": TOKEN, "action": "delete"})
    assert db_session.get(Plan, plan.id) is None
    assert db_session.query(Task).count() == 0


def test_azioni_dei_task(client, make_plan):
    plan = make_plan(models=("fake:ok", "fake:ok"), status=WAITING_CREDITS)
    first, second = tasks_of(plan)
    first.status = WAITING_CREDITS
    first.waiting_retries = 10
    second.status = RUNNING
    db_session.commit()
    # ogni richiesta chiude la sessione (teardown): si lavora con gli id
    plan_id, first_id, second_id = plan.id, first.id, second.id

    client.post(f"/task/{first_id}/action", data={"csrf_token": TOKEN, "action": "continue"})
    first = db_session.get(Task, first_id)
    assert first.status == PENDING and first.waiting_retries == 0
    assert db_session.get(Plan, plan_id).status == PENDING

    client.post(f"/task/{second_id}/action", data={"csrf_token": TOKEN, "action": "skip"})
    assert db_session.get(Task, second_id).cancel_requested is True  # in esecuzione: lo ferma il runner

    client.post(f"/task/{first_id}/action", data={"csrf_token": TOKEN, "action": "skip"})
    assert db_session.get(Task, first_id).status == SKIPPED
    client.post(f"/task/{first_id}/action", data={"csrf_token": TOKEN, "action": "retry"})
    assert db_session.get(Task, first_id).status == PENDING


def test_autenticazione_basic(monkeypatch):
    monkeypatch.setenv("WEB_USERNAME", "alnao")
    monkeypatch.setenv("WEB_PASSWORD", "segreta")
    test_client = app_module.create_app().test_client()
    assert test_client.get("/").status_code == 401
    assert test_client.get("/", auth=("alnao", "sbagliata")).status_code == 401
    assert test_client.get("/", auth=("alnao", "segreta")).status_code == 200
