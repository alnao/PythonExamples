"""PlanOrchestrator con FakeGit e provider fake: flusso completo, errori, ripresa, pulizia, stop."""

from datetime import timedelta

from conftest import tasks_of

from python.database import (
    COMPLETED,
    FAILED,
    PENDING,
    SKIPPED,
    STOPPED,
    WAITING_CREDITS,
    Plan,
    db_session,
    utcnow,
)
from python.logger import plan_log_path
from python.plan_orchestrator import PlanOrchestrator


def run(plan_id, git_class):
    return PlanOrchestrator(git_factory=git_class, sleep=lambda s: None).execute_plan(plan_id)


def test_piano_completo(make_plan, fake_git):
    plan = make_plan(models=("fake:ok", "fake:ok"), push_final=True)
    tasks_of(plan)[1].commit_after_task = False
    db_session.commit()
    assert run(plan.id, fake_git) == COMPLETED
    git = fake_git.instances[0]
    commits = [c[1] for c in git.calls if c[0] == "commit"]
    assert commits == ["runner: passo 1 - test", "runner: final report - test"]
    assert ("push", "lavoro") in git.calls
    plan = db_session.get(Plan, plan.id)
    assert plan.started_at and plan.finished_at
    assert [t.status for t in tasks_of(plan)] == [COMPLETED, COMPLETED]
    assert tasks_of(plan)[0].last_commit_hash == "hash1"
    log = plan_log_path(plan).read_text()
    # prima questi messaggi venivano scartati (log senza titolo)
    assert "Task 1 (ID" in log and "Esecuzione del piano terminata con successo" in log
    # il log del piano viene copiato nel repository insieme ai report
    assert (git.workspace / ".alNaoAgentLogs").is_dir()


def test_piano_senza_titolo_scrive_comunque_il_log(make_plan, fake_git):
    plan = make_plan(title=None)
    assert run(plan.id, fake_git) == COMPLETED
    assert "senza-titolo" in str(plan_log_path(plan))
    assert plan_log_path(plan).read_text()


def test_task_fallito_ferma_il_piano(make_plan, fake_git):
    plan = make_plan(models=("fake:ok", "fake:fail", "fake:ok"))
    assert run(plan.id, fake_git) == FAILED
    plan = db_session.get(Plan, plan.id)
    assert "Task 2" in plan.error_message
    assert [t.status for t in tasks_of(plan)] == [COMPLETED, FAILED, PENDING]


def test_eccezione_registrata_nel_log(make_plan, fake_git):
    class BrokenGit(fake_git):
        def clone_or_pull(self, branch):
            raise RuntimeError("Authentication failed for 'https://github.com/x.git'")

    plan = make_plan()
    assert run(plan.id, BrokenGit) == FAILED
    plan = db_session.get(Plan, plan.id)
    assert "Authentication failed" in plan.error_message
    assert "Piano fallito con eccezione: Authentication failed" in plan_log_path(plan).read_text()


def test_url_gh_di_un_piano_salvato_e_ripresa_dopo_errore_al_clone(make_plan, fake_git, tmp_path):
    # il caso del log: piano salvato con "gh repo clone ..." fallito al clone, poi "Riprendi"
    base = tmp_path / "base" / "p"
    (base / "workspace" / "residuo").mkdir(parents=True)

    class FailingOnce(fake_git):
        failed = False

        def clone_or_pull(self, branch):
            if not FailingOnce.failed:
                FailingOnce.failed = True
                raise RuntimeError("fatal: repository does not exist")
            super().clone_or_pull(branch)

    plan = make_plan(repo_url="gh repo clone alnao/AngularReactNodeExamples", base_dir=str(base), clean_base_dir=True)
    assert run(plan.id, FailingOnce) == FAILED
    (base / "workspace" / "residuo").mkdir(parents=True, exist_ok=True)
    assert run(plan.id, FailingOnce) == COMPLETED
    git = FailingOnce.instances[-1]
    assert git.repo_url == "https://github.com/alnao/AngularReactNodeExamples.git"
    assert ("clone_or_pull", "main") in git.calls  # nessun task era partito: si riparte da capo
    assert not (base / "workspace" / "residuo").exists()  # "Cancella sorgente" applicato
    assert "URL del repository convertito" in plan_log_path(plan).read_text()


def test_cartella_base_fuori_dalla_radice_consentita(make_plan, fake_git, tmp_path):
    outside = tmp_path / "fuori"
    (outside / "workspace").mkdir(parents=True)
    (outside / "dato-importante.txt").write_text("non cancellare")
    plan = make_plan(base_dir=str(outside), clean_base_dir=True)
    assert run(plan.id, fake_git) == FAILED
    assert "ALLOWED_WORKSPACE_ROOT" in db_session.get(Plan, plan.id).error_message
    assert (outside / "dato-importante.txt").exists() and (outside / "workspace").exists()


def test_cancella_sorgente_solo_workspace_e_solo_alla_prima_esecuzione(make_plan, fake_git, tmp_path):
    base = tmp_path / "base" / "p"
    (base / "workspace" / "vecchio").mkdir(parents=True)
    (base / "altro-progetto").mkdir()
    plan = make_plan(base_dir=str(base), clean_base_dir=True, models=("fake:rate-limit-once",))
    assert run(plan.id, fake_git) == WAITING_CREDITS
    assert not (base / "workspace" / "vecchio").exists()  # workspace pulito
    assert (base / "altro-progetto").exists()  # il resto della cartella base resta
    (base / "workspace" / "lavoro-in-corso.txt").write_text("modifiche del task interrotto")

    task = tasks_of(plan)[0]
    task.retry_at = utcnow() - timedelta(seconds=1)
    db_session.commit()
    assert run(plan.id, fake_git) == COMPLETED
    # ripresa: nessuna pulizia, niente clone, si resta sul work branch
    assert (base / "workspace" / "lavoro-in-corso.txt").exists()
    resumed = fake_git.instances[-1]
    assert ("resume_work_branch", "lavoro") in resumed.calls
    assert not any(c[0] == "clone_or_pull" for c in resumed.calls)


def test_waiting_credits_non_ancora_scaduto(make_plan, fake_git):
    plan = make_plan(models=("fake:rate-limit",))
    assert run(plan.id, fake_git) == WAITING_CREDITS
    plan = db_session.get(Plan, plan.id)
    assert plan.status == WAITING_CREDITS
    # se il piano parte prima del retry_at, il task non viene rieseguito
    assert run(plan.id, fake_git) == WAITING_CREDITS
    assert tasks_of(plan)[0].attempts == 1


def test_task_saltato_e_stop_tra_i_task(make_plan, fake_git):
    plan = make_plan(models=("fake:ok", "fake:ok", "fake:ok"))
    tasks_of(plan)[0].status = SKIPPED
    db_session.commit()

    class StopAfterFirstCommit(fake_git):
        def commit_step(self, message):
            db_session.get(Plan, plan.id).stop_requested = True
            db_session.commit()
            return super().commit_step(message)

    plan.task_delay_seconds = 1
    db_session.commit()
    assert run(plan.id, StopAfterFirstCommit) == STOPPED
    assert [t.status for t in tasks_of(plan)] == [SKIPPED, COMPLETED, PENDING]
