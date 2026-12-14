"""GitHub Copilot CLI: copilot -s --allow-all --yolo --model <modello> -p "<prompt>"."""

from python.providers.abstract_cli_provider import AbstractCLIProvider


class CopilotCLIProvider(AbstractCLIProvider):
    name = "copilot"

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        cmd = ["copilot", "-s", "--allow-all", "--yolo"]
        if self.model_name:
            cmd += ["--model", self.model_name]
        return cmd + ["-p", prompt]
