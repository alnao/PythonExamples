"""Classe base dei provider: esecuzione comune, ogni provider definisce solo il suo comando.

Prima ogni provider ripeteva subprocess.run senza timeout e il runner ignorava il codice di
uscita: una CLI non installata o andata in errore risultava un task completato.
"""

import abc
import re
from collections.abc import Callable
from dataclasses import dataclass

from python.process import format_command, run_process, wrap_command

HTTP_429 = re.compile(r"\b429\b")  # il codice HTTP, non un numero che contiene 429

GENERIC_RATE_LIMIT_KEYWORDS = (
    "rate limit",
    "rate_limit",
    "ratelimit",
    "quota exceeded",
    "quota_exceeded",
    "resource_exhausted",
    "resource exhausted",
    "too many requests",
    "out of credits",
    "insufficient credits",
    "usage limit",
    "limit exceeded",
)


@dataclass
class CLIResult:
    code: int
    stdout: str
    stderr: str
    text: str  # testo della risposta dell'agente (per Claude: il campo "result" del JSON)
    duration_seconds: float = 0.0
    timed_out: bool = False
    cancelled: bool = False
    is_error: bool = False
    session_id: str | None = None
    cost_usd: float | None = None

    @property
    def failed(self) -> bool:
        return self.code != 0 or self.is_error or self.timed_out or self.cancelled


class AbstractCLIProvider(abc.ABC):
    name = "cli"
    supports_resume = False
    rate_limit_keywords: tuple[str, ...] = GENERIC_RATE_LIMIT_KEYWORDS

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name

    @abc.abstractmethod
    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        """Comando da eseguire (lista di argomenti, il prompt è uno degli argomenti)."""

    def parse_output(self, stdout: str) -> dict:
        """Estrae il testo della risposta (e per Claude sessione e costo) dall'output."""
        return {"text": stdout}

    def execute(
        self,
        prompt: str,
        log_cb: Callable[[str], None],
        cwd: str | None = None,
        timeout_seconds: float | None = None,
        should_cancel: Callable[[], bool] | None = None,
        resume_session_id: str | None = None,
    ) -> CLIResult:
        cmd = wrap_command(self.build_command(prompt, resume_session_id), cwd)
        log_cb(f"EXEC CMD: {format_command(cmd)}")
        process = run_process(cmd, cwd=cwd, timeout_seconds=timeout_seconds, should_cancel=should_cancel)
        parsed = self.parse_output(process.stdout) if process.stdout else {"text": ""}
        result = CLIResult(
            code=process.code,
            stdout=process.stdout,
            stderr=process.stderr,
            text=parsed.get("text") or "",
            duration_seconds=process.duration_seconds,
            timed_out=process.timed_out,
            cancelled=process.cancelled,
            is_error=bool(parsed.get("is_error")),
            session_id=parsed.get("session_id"),
            cost_usd=parsed.get("cost_usd"),
        )
        log_cb(f"EXIT CODE: {result.code} in {result.duration_seconds:.1f}s")
        if result.text.strip():
            log_cb(f"RISPOSTA: {result.text.strip()[:500]}")
        if result.stderr.strip():
            log_cb(f"STDERR: {result.stderr.strip()[:1000]}")
        return result

    def is_rate_limited(self, result: CLIResult) -> bool:
        """Rate limit / crediti esauriti, cercati solo se il comando è fallito.

        Prima le parole chiave si cercavano anche nella risposta di un'esecuzione riuscita:
        un task che parlava di "errori 429" veniva scambiato per un rate limit e rieseguito.
        """
        if result.timed_out or result.cancelled:
            return False
        if result.code == 0 and not result.is_error:
            return False
        text = f"{result.stderr}\n{result.stdout}\n{result.text}".lower()
        if HTTP_429.search(text):
            return True
        return any(keyword in text for keyword in self.rate_limit_keywords)

    def label(self) -> str:
        return f"{self.name}:{self.model_name}" if self.model_name else self.name
