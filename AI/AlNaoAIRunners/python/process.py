"""Esecuzione dei comandi esterni (CLI degli agenti e comando di validazione).

- timeout: un comando bloccato (per esempio in attesa di input) viene terminato;
- should_cancel: funzione controllata ogni pochi secondi, per fermare il comando dalla pagina web;
- il comando parte in un nuovo gruppo di processi: lo stop termina anche i processi figli;
- stdin chiuso: una CLI che chiede conferme riceve subito "fine input" invece di restare in attesa;
- CLI_WRAPPER: prefisso opzionale (sudo -u ..., docker run ...) per eseguire i comandi in una sandbox.
"""

import os
import shlex
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass

from python.config import settings


@dataclass
class ProcessResult:
    code: int
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False
    cancelled: bool = False


def wrap_command(cmd: list[str], cwd: str | None) -> list[str]:
    """Aggiunge CLI_WRAPPER davanti al comando; {cwd} viene sostituito con la cartella di lavoro."""
    wrapper = settings().cli_wrapper
    if not wrapper:
        return cmd
    return shlex.split(wrapper.replace("{cwd}", shlex.quote(cwd or os.getcwd()))) + cmd


def format_command(cmd: list[str], max_arg_length: int = 200) -> str:
    """Comando leggibile per i log: gli argomenti lunghi (il prompt) vengono accorciati."""
    parts = []
    for arg in cmd:
        if len(arg) > max_arg_length:
            arg = f"{arg[:max_arg_length]}... [{len(arg)} caratteri]"
        parts.append(shlex.quote(arg))
    return " ".join(parts)


def _kill_group(proc: subprocess.Popen) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            return
        try:
            proc.wait(timeout=5)
            return
        except subprocess.TimeoutExpired:
            continue


def run_process(
    cmd: list[str] | str,
    cwd: str | None = None,
    timeout_seconds: float | None = None,
    should_cancel: Callable[[], bool] | None = None,
    env: dict | None = None,
    shell: bool = False,
    poll_seconds: float = 2.0,
) -> ProcessResult:
    start = time.monotonic()
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            shell=shell,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            start_new_session=True,
        )
    except FileNotFoundError as e:
        return ProcessResult(127, "", f"Comando non trovato: {e.filename or cmd}", 0.0)
    except OSError as e:
        return ProcessResult(126, "", f"Impossibile eseguire il comando: {e}", 0.0)

    timed_out = cancelled = False
    while True:
        try:
            stdout, stderr = proc.communicate(timeout=poll_seconds)
            break
        except subprocess.TimeoutExpired:
            elapsed = time.monotonic() - start
            if timeout_seconds and elapsed > timeout_seconds:
                timed_out = True
            elif should_cancel and should_cancel():
                cancelled = True
            else:
                continue
            _kill_group(proc)
            stdout, stderr = proc.communicate()
            break

    if timed_out:
        stderr = (stderr or "") + f"\n[TIMEOUT] comando terminato dopo {timeout_seconds:.0f} secondi"
    if cancelled:
        stderr = (stderr or "") + "\n[STOP] comando fermato su richiesta dell'utente"
    return ProcessResult(
        code=proc.returncode,
        stdout=stdout or "",
        stderr=stderr or "",
        duration_seconds=round(time.monotonic() - start, 3),
        timed_out=timed_out,
        cancelled=cancelled,
    )
