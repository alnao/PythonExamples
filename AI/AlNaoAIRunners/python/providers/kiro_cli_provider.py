"""Kiro CLI: kiro-cli chat --no-interactive --trust-all-tools --model <modello> "<prompt>"."""

from python.providers.abstract_cli_provider import GENERIC_RATE_LIMIT_KEYWORDS, AbstractCLIProvider


class KiroCLIProvider(AbstractCLIProvider):
    name = "kiro"
    rate_limit_keywords = GENERIC_RATE_LIMIT_KEYWORDS + ("waiting_credits",)

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        cmd = ["kiro-cli", "chat", "--no-interactive", "--trust-all-tools"]
        if self.model_name and self.model_name.lower() not in ("kiro", "kiro-cli", ""):
            cmd += ["--model", self.model_name]
        return cmd + [prompt]
