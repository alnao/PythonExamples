"""Crea un piano dimostrativo che usa il provider "fake" (nessuna AI, nessun credito).

Uso:  python seed_db.py <url del repository> [main branch]
Richiede ENABLE_FAKE_PROVIDER=true nel .env. Non cancella i piani esistenti
(la versione precedente svuotava le tabelle plans e tasks).
"""

import sys
import uuid

from python.config import settings
from python.database import PENDING, Plan, Task, db_session, utcnow
from python.migrations import upgrade_db

DEMO_TASKS = [
    ("Analyst", "fake:ok", "Analizza il repository e scrivi il contesto", "analisi", True),
    ("Coder", "fake:fix-on-retry", "Scrivi il codice: la validazione fallisce la prima volta", "codice", True),
    ("Reviewer", "fake:ok", "Rivedi le modifiche senza commit separato", "revisione", False),
    ("Documenter", "fake:rate-limit-once", "Aggiorna la documentazione (rate limit simulato una volta)", "documentazione", True),
]


def seed(repo_url: str, branch: str) -> str:
    cfg = settings()
    if not cfg.enable_fake_provider:
        raise SystemExit("Imposta ENABLE_FAKE_PROVIDER=true nel .env per usare il piano demo")
    upgrade_db()
    plan_id = f"plan-{uuid.uuid4().hex[:8]}"
    db_session.add(
        Plan(
            id=plan_id,
            title="Demo provider fake",
            repo_url=repo_url,
            branch=branch,
            work_branch="alnao-ai-agent-demo",
            base_dir=str(cfg.base_workspace_dir / "demo"),
            schedule_time=utcnow(),
            commit_prefix="alnao-ai-runner",
            commit_suffix=" - demo",
            push_final=False,
            clean_base_dir=True,
            task_delay_seconds=2,
            validation_command="test -f fake-output/fixed.flag || test ! -f fake-output/started.txt",
            max_fix_attempts=2,
            status=PENDING,
            created_at=utcnow(),
        )
    )
    for order, (agent, model, prompt, commit_msg, commit) in enumerate(DEMO_TASKS, start=1):
        db_session.add(
            Task(plan_id=plan_id, step_order=order, agent=agent, model=model, prompt=prompt,
                 commit_msg=commit_msg, commit_after_task=commit, status=PENDING)
        )
    db_session.commit()
    return plan_id


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    created = seed(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "main")
    print(f"Creato il piano demo {created}: il worker lo esegue al prossimo controllo")
