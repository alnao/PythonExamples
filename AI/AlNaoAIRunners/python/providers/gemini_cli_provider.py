"""Gemini CLI: gemini --model <modello> --yolo -p "<prompt>" (--yolo: modifica i file senza conferme)."""

from python.providers.abstract_cli_provider import AbstractCLIProvider


class GeminiCLIProvider(AbstractCLIProvider):
    name = "gemini"

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        cmd = ["gemini"]
        if self.model_name and self.model_name.lower() not in ("gemini", ""):
            cmd += ["--model", self.model_name]
        return cmd + ["--yolo", "-p", prompt]
