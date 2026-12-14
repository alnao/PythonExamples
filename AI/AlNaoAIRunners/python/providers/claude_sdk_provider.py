"""Provider "claude-sdk:<modello>": Claude tramite Claude Agent SDK (claude-agent-sdk), Claude Code come libreria.

Rispetto alla CLI (claude -p):
- i permessi sono controllati da codice: un hook PreToolUse blocca ogni percorso fuori dal
  workspace (anche in lettura) e i comandi git che scrivono, prima che lo strumento venga eseguito;
- esito, sessione, costo e codice HTTP degli errori arrivano già strutturati (ResultMessage):
  il rate limit si riconosce da api_error_status 429 o dall'errore "rate_limit"/"billing_error";
- CLAUDE_SDK_MAX_BUDGET_USD mette un tetto di spesa a ogni esecuzione;
- CLAUDE_SDK_SETTING_SOURCES (default "project") carica CLAUDE.md e .claude/settings.json del
  repository ma non le impostazioni globali dell'utente.

Autenticazione: quella del Claude Code della macchina oppure ANTHROPIC_API_KEY (consigliata per
un worker che gira da solo, per esempio su EC2).
"""

import asyncio
import time
from pathlib import Path

from python.agent_tools import check_claude_tool
from python.config import settings
from python.providers.abstract_cli_provider import AbstractCLIProvider, CLIResult
from python.providers.claude_cli_provider import ClaudeCLIProvider

GUARDED_TOOLS = "Read|Write|Edit|MultiEdit|NotebookEdit|Glob|Grep|Bash"
CREDIT_ERRORS = {"rate_limit": "rate limit", "billing_error": "out of credits (billing_error)"}


class ClaudeSDKProvider(AbstractCLIProvider):
    name = "claude-sdk"
    supports_resume = True
    rate_limit_keywords = ClaudeCLIProvider.rate_limit_keywords

    def __init__(self, model_name: str | None = None, query_fn=None):
        super().__init__(model_name)
        self.query_fn = query_fn  # nei test: un finto query() dell'SDK

    def build_command(self, prompt: str, resume_session_id: str | None = None) -> list[str]:
        raise NotImplementedError("claude-sdk non esegue un comando esterno: usa execute()")

    def build_options(self, cwd: str, log_cb, resume_session_id: str | None, stderr_lines: list[str]):
        from claude_agent_sdk import ClaudeAgentOptions, HookMatcher

        cfg = settings()
        root = Path(cwd).resolve()

        async def guard(input_data, tool_use_id, context):
            tool = input_data.get("tool_name", "")
            reason = check_claude_tool(tool, input_data.get("tool_input") or {}, root)
            if not reason:
                return {}
            log_cb(f"BLOCCATO {tool}: {reason}")
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            }

        model = self.model_name if self.model_name and self.model_name.lower() not in ("claude", "") else None
        return ClaudeAgentOptions(
            model=model,
            cwd=str(root),
            system_prompt={"type": "preset", "preset": "claude_code"},
            permission_mode=cfg.claude_permission_mode or None,
            allowed_tools=[t.strip() for t in cfg.claude_allowed_tools.split(",") if t.strip()],
            disallowed_tools=[t.strip() for t in cfg.claude_disallowed_tools.split(",") if t.strip()],
            setting_sources=cfg.claude_sdk_setting_sources,
            max_turns=cfg.agent_max_turns,
            max_budget_usd=cfg.claude_sdk_max_budget_usd,
            resume=resume_session_id,
            hooks={"PreToolUse": [HookMatcher(matcher=GUARDED_TOOLS, hooks=[guard], on_failure="block")]},
            stderr=stderr_lines.append,
        )

    def execute(self, prompt, log_cb, cwd=None, timeout_seconds=None, should_cancel=None, resume_session_id=None):
        start = time.monotonic()
        try:
            import claude_agent_sdk as sdk
        except ImportError:
            return CLIResult(127, "", "Pacchetto claude-agent-sdk non installato: pip install claude-agent-sdk", "")

        stderr_lines: list[str] = []
        options = self.build_options(cwd or ".", log_cb, resume_session_id, stderr_lines)
        log_cb(
            f"EXEC SDK: claude-agent-sdk modello={options.model or 'default'} permessi={options.permission_mode} "
            f"cwd={options.cwd}" + (f" resume={resume_session_id}" if resume_session_id else "")
        )
        state = {"text": "", "is_error": False, "session_id": None, "cost": None, "code": 0, "stderr": [], "subtype": None}

        def handle(message) -> None:
            if isinstance(message, sdk.AssistantMessage):
                if message.error:
                    state["stderr"].append(f"errore dell'assistente: {CREDIT_ERRORS.get(message.error, message.error)}")
                for block in message.content:
                    if isinstance(block, sdk.TextBlock) and block.text.strip():
                        log_cb(f"CLAUDE: {block.text.strip()[:300]}")
                    elif isinstance(block, sdk.ToolUseBlock):
                        log_cb(f"TOOL {block.name}: {str(block.input)[:200]}")
            elif isinstance(message, sdk.ResultMessage):
                state.update(
                    text=message.result or "",
                    is_error=message.is_error,
                    session_id=message.session_id,
                    cost=message.total_cost_usd,
                    subtype=message.subtype,
                )
                if message.api_error_status:
                    state["stderr"].append(f"API error status {message.api_error_status}")
                    if message.api_error_status == 429:
                        state["stderr"].append("rate limit (429)")
                for error in message.errors or []:
                    state["stderr"].append(error)
                log_cb(f"RISULTATO SDK: {message.subtype}, {message.num_turns} turni, costo {message.total_cost_usd} USD")

        async def consume():
            query_fn = self.query_fn or sdk.query
            async for message in query_fn(prompt=prompt, options=options):
                handle(message)

        async def run() -> tuple[bool, bool]:
            task = asyncio.create_task(consume())
            timed_out = cancelled = False
            while not task.done():
                await asyncio.wait({task}, timeout=2)
                if task.done():
                    break
                if timeout_seconds and time.monotonic() - start > timeout_seconds:
                    timed_out = True
                elif should_cancel and should_cancel():
                    cancelled = True
                else:
                    continue
                task.cancel()  # chiudendo la sessione l'SDK termina il processo della CLI
                break
            try:
                await task
            except asyncio.CancelledError:
                pass
            except sdk.CLINotFoundError as e:
                state["code"] = 127
                state["stderr"].append(str(e))
            except sdk.ProcessError as e:  # anche ResultError, dopo un ResultMessage con is_error
                state["code"] = e.exit_code or 1
                state["stderr"].append(str(e))
            except sdk.ClaudeSDKError as e:
                state["code"] = 1
                state["stderr"].append(str(e))
            return timed_out, cancelled

        timed_out, cancelled = asyncio.run(run())
        if timed_out:
            state["stderr"].append(f"[TIMEOUT] fermato dopo {timeout_seconds:.0f} secondi")
        if cancelled:
            state["stderr"].append("[STOP] fermato su richiesta dell'utente")
        if (state["subtype"] or "").startswith("error"):
            # error_max_turns, error_max_budget_usd, error_during_execution: mai un successo
            state["is_error"] = True
        if state["subtype"] == "error_max_budget_usd":
            state["stderr"].append(f"Superato CLAUDE_SDK_MAX_BUDGET_USD ({settings().claude_sdk_max_budget_usd} USD)")
        code = state["code"] or (1 if state["is_error"] or timed_out or cancelled else 0)
        stderr = "\n".join(state["stderr"] + stderr_lines[-50:])
        return CLIResult(
            code=code,
            stdout=state["text"],
            stderr=stderr,
            text=state["text"],
            duration_seconds=round(time.monotonic() - start, 3),
            timed_out=timed_out,
            cancelled=cancelled,
            is_error=state["is_error"],
            session_id=state["session_id"],
            cost_usd=state["cost"],
        )
