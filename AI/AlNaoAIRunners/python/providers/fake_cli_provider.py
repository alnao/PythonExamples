"""Provider finto per provare il runner senza AI e senza crediti (ENABLE_FAKE_PROVIDER=true).

Esegue python/providers/fake_cli.py come processo separato, quindi passa dallo stesso codice
delle CLI vere (timeout, stop, codice di uscita, rate limit). Il modello sceglie lo scenario:
ok, fail, stop-failure, rate-limit, rate-limit-once, fix-on-retry, slow.
"""

import sys
from pathlib import Path

from python.providers.abstract_cli_provider import AbstractCLIProvider

FAKE_CLI = Path(__file__).with_name("fake_cli.py")


class FakeCLIProvider(AbstractCLIProvider):
    name = "fake"

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        return [sys.executable, str(FAKE_CLI), self.model_name or "ok", prompt]
