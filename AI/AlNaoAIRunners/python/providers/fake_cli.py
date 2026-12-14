"""CLI finta usata dal provider "fake": simula un agente senza chiamare nessuna AI.

Uso: python fake_cli.py <scenario> "<prompt>"   (eseguita nella cartella del workspace)
"""

import hashlib
import os
import sys
import time
from pathlib import Path


def state_dir() -> Path:
    # dentro .git il file di stato non finisce mai nei commit
    path = Path(".git") if Path(".git").is_dir() else Path(".fake-state")
    path.mkdir(exist_ok=True)
    return path


def write_output(name: str, prompt: str) -> Path:
    out = Path("fake-output")
    out.mkdir(exist_ok=True)
    path = out / name
    path.write_text(f"File creato dalla CLI finta.\nPrompt:\n{prompt}\n", encoding="utf-8")
    return path


def ok(prompt: str) -> int:
    n = len(list(Path("fake-output").glob("step-*.txt"))) + 1 if Path("fake-output").exists() else 1
    path = write_output(f"step-{n}.txt", prompt)
    print(f"Fatto: creato {path}")
    return 0


def main() -> int:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "ok"
    prompt = sys.argv[2] if len(sys.argv) > 2 else ""

    if scenario == "ok":
        return ok(prompt)
    if scenario == "fail":
        print("Errore simulato della CLI", file=sys.stderr)
        return 1
    if scenario == "stop-failure":
        print("Non riesco a completare il task: STOP_FAILURE")
        return 0
    if scenario == "rate-limit":
        print("Error: rate limit exceeded (429), riprova più tardi", file=sys.stderr)
        return 1
    if scenario == "rate-limit-once":
        # chiave = testo del task (dopo "Task:"): alla ripresa il resto del prompt cambia (contesto)
        task_text = prompt.rsplit("Task:", 1)[-1].strip()
        marker = state_dir() / f"fake-rate-limit-{hashlib.sha1(task_text.encode()).hexdigest()[:10]}"
        if not marker.exists():
            marker.write_text("rate limit già simulato\n", encoding="utf-8")
            print("Error: rate limit exceeded (429), riprova più tardi", file=sys.stderr)
            return 1
        return ok(prompt)
    if scenario == "fix-on-retry":
        if "Validazione fallita" in prompt:
            path = write_output("fixed.flag", prompt)
            print(f"Correzione applicata: creato {path}")
        else:
            write_output("started.txt", prompt)
            print("Prima versione scritta (senza fixed.flag: la validazione fallirà)")
        return 0
    if scenario == "slow":
        seconds = int(os.getenv("FAKE_SLOW_SECONDS", "300"))
        for i in range(seconds):
            print(f"lavoro... {i + 1}/{seconds}", flush=True)
            time.sleep(1)
        return ok(prompt)
    print(f"Scenario sconosciuto: {scenario}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
