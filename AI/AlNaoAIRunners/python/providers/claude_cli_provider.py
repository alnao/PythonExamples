"""Claude Code in modalità non interattiva: claude -p "<prompt>" --output-format json.

- --permission-mode (CLAUDE_PERMISSION_MODE, default acceptEdits): senza un permesso esplicito
  Claude in modalità -p non può modificare i file; gli altri provider usano già --yolo/--allow-all;
- --allowedTools / --disallowedTools: comandi consentiti (es. i test) e vietati (git che scrive);
- --output-format json: esito (is_error), sessione (per --resume) e costo della chiamata;
- rimosso -w: nelle versioni recenti è --worktree e le modifiche finirebbero in un worktree
  separato, fuori dal workspace dove il runner fa i commit.
"""

import json

from python.config import settings
from python.providers.abstract_cli_provider import GENERIC_RATE_LIMIT_KEYWORDS, AbstractCLIProvider


class ClaudeCLIProvider(AbstractCLIProvider):
    name = "claude"
    supports_resume = True
    rate_limit_keywords = GENERIC_RATE_LIMIT_KEYWORDS + (
        "you've hit your limit",
        "usage limit reached",
        "overloaded",
    )

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        cfg = settings()
        cmd = ["claude"]
        if self.model_name and self.model_name.lower() not in ("claude", ""):
            cmd += ["--model", self.model_name]
        cmd += ["--output-format", "json"]
        if cfg.claude_permission_mode:
            cmd += ["--permission-mode", cfg.claude_permission_mode]
        if cfg.claude_allowed_tools:
            cmd += ["--allowedTools", cfg.claude_allowed_tools]
        if cfg.claude_disallowed_tools:
            cmd += ["--disallowedTools", cfg.claude_disallowed_tools]
        if resume_session_id:
            cmd += ["--resume", resume_session_id]
        # -p (--print) per ultimo: le opzioni con più valori sopra non "mangiano" il prompt
        cmd += ["-p", prompt]
        return cmd

    def parse_output(self, stdout: str) -> dict:
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError:
            return {"text": stdout}
        if not isinstance(data, dict):
            return {"text": stdout}
        return {
            "text": str(data.get("result") or ""),
            "is_error": bool(data.get("is_error")),
            "session_id": data.get("session_id"),
            "cost_usd": data.get("total_cost_usd"),
        }
