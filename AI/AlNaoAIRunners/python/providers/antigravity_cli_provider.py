"""Antigravity CLI (agy): agy --dangerously-skip-permissions -p "<prompt>".

La CLI agy (versione 1.0.4) non ha un'opzione per scegliere il modello nella singola chiamata:
usa quello configurato nel client (TUI o ~/.gemini/antigravity-cli/settings.json). I modelli
in MODELS_Antigravity del .env servono solo per la scelta e la visualizzazione nell'interfaccia.
"""

from python.providers.abstract_cli_provider import AbstractCLIProvider


class AntigravityCLIProvider(AbstractCLIProvider):
    name = "antigravity"

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        return ["agy", "--dangerously-skip-permissions", "-p", prompt]
