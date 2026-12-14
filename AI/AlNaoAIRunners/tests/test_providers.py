"""Provider: comandi costruiti, riconoscimento del rate limit, esecuzione con timeout, stop e wrapper."""

import json
import sys

import pytest

from python.config import available_models
from python.process import run_process
from python.providers import (
    AntigravityCLIProvider,
    ClaudeCLIProvider,
    CLIProviderFactory,
    CLIResult,
    CopilotCLIProvider,
    FakeCLIProvider,
    GeminiCLIProvider,
    KiroCLIProvider,
)


def result(code=0, stdout="", stderr="", text=None, is_error=False):
    return CLIResult(code=code, stdout=stdout, stderr=stderr, text=stdout if text is None else text, is_error=is_error)


# ---------- comandi ----------


def test_claude_command_permessi_json_e_niente_worktree():
    cmd = ClaudeCLIProvider("claude-sonnet-5-5").build_command("fai X")
    assert cmd[:3] == ["claude", "--model", "claude-sonnet-5-5"]
    assert "-w" not in cmd
    assert cmd[cmd.index("--output-format") + 1] == "json"
    assert cmd[cmd.index("--permission-mode") + 1] == "acceptEdits"
    assert "Bash(git push:*)" in cmd[cmd.index("--disallowedTools") + 1]
    assert cmd[-2:] == ["-p", "fai X"]  # il prompt per ultimo, dopo le opzioni con più valori


def test_claude_command_resume_e_configurazione(monkeypatch):
    monkeypatch.setenv("CLAUDE_PERMISSION_MODE", "bypassPermissions")
    monkeypatch.setenv("CLAUDE_ALLOWED_TOOLS", "Bash(pytest:*)")
    monkeypatch.setenv("CLAUDE_DISALLOWED_TOOLS", "none")
    cmd = ClaudeCLIProvider("claude").build_command("continua", resume_session_id="sess-1")
    assert "--model" not in cmd
    assert cmd[cmd.index("--permission-mode") + 1] == "bypassPermissions"
    assert cmd[cmd.index("--allowedTools") + 1] == "Bash(pytest:*)"
    assert "--disallowedTools" not in cmd
    assert cmd[cmd.index("--resume") + 1] == "sess-1"


def test_comandi_degli_altri_provider():
    assert GeminiCLIProvider("gemini-2.5-pro").build_command("p") == ["gemini", "--model", "gemini-2.5-pro", "--yolo", "-p", "p"]
    assert CopilotCLIProvider("gpt-5-mini").build_command("p") == [
        "copilot", "-s", "--allow-all", "--yolo", "--model", "gpt-5-mini", "-p", "p"]
    assert KiroCLIProvider("auto").build_command("p")[-3:] == ["--model", "auto", "p"]
    assert AntigravityCLIProvider("x").build_command("p") == ["agy", "--dangerously-skip-permissions", "-p", "p"]


def test_claude_parse_output_json():
    out = json.dumps({"result": "fatto", "is_error": False, "session_id": "abc", "total_cost_usd": 0.12})
    assert ClaudeCLIProvider().parse_output(out) == {"text": "fatto", "is_error": False, "session_id": "abc", "cost_usd": 0.12}
    assert ClaudeCLIProvider().parse_output("testo semplice") == {"text": "testo semplice"}


# ---------- factory ----------


def test_factory():
    assert isinstance(CLIProviderFactory.get_provider("claude:opus"), ClaudeCLIProvider)
    assert isinstance(CLIProviderFactory.get_provider("copilot:gpt-5-mini"), CopilotCLIProvider)
    assert isinstance(CLIProviderFactory.get_provider("kiro-cli:auto"), KiroCLIProvider)
    assert isinstance(CLIProviderFactory.get_provider("fake:ok"), FakeCLIProvider)
    assert isinstance(CLIProviderFactory.get_provider("gemini-2.5-pro"), GeminiCLIProvider)  # senza prefisso
    with pytest.raises(ValueError, match="sconosciuto"):
        CLIProviderFactory.get_provider("openai:gpt")


def test_factory_fake_disattivato(monkeypatch):
    monkeypatch.setenv("ENABLE_FAKE_PROVIDER", "false")
    with pytest.raises(ValueError, match="ENABLE_FAKE_PROVIDER"):
        CLIProviderFactory.get_provider("fake:ok")
    assert all(not group.startswith("Fake") for group in available_models())


def test_available_models_con_fake():
    models = available_models()
    assert models["Claude"] == {"claude:sonnet": "Claude Sonnet", "claude:opus": "Claude Opus"}
    assert "fake:rate-limit-once" in models["Fake (test senza AI)"]


# ---------- rate limit ----------


@pytest.mark.parametrize(
    "provider, res, expected",
    [
        # risposta riuscita che parla di 429: NON è un rate limit (prima veniva rieseguita)
        (GeminiCLIProvider(), result(0, "Gestisco gli errori HTTP 429 e il rate limit"), False),
        (GeminiCLIProvider(), result(1, stderr="RESOURCE_EXHAUSTED: quota exceeded"), True),
        (CopilotCLIProvider(), result(1, stderr="Error 429 Too Many Requests"), True),
        (CopilotCLIProvider(), result(1, stderr="errore nel file riga 14290"), False),  # 429 dentro un numero
        (ClaudeCLIProvider(), result(1, text="You've hit your limit · resets 3pm", is_error=True), True),
        (ClaudeCLIProvider(), result(1, stderr="model not found"), False),
        (KiroCLIProvider(), result(1, stderr="WAITING_CREDITS"), True),
    ],
)
def test_rate_limit(provider, res, expected):
    assert provider.is_rate_limited(res) is expected


# ---------- esecuzione reale di processi ----------


def test_execute_fake_ok(tmp_path):
    logs = []
    res = FakeCLIProvider("ok").execute("crea un file", logs.append, cwd=str(tmp_path))
    assert res.code == 0 and not res.failed
    assert (tmp_path / "fake-output" / "step-1.txt").exists()
    assert any(line.startswith("EXEC CMD:") for line in logs)


def test_cli_non_installata(tmp_path):
    class Missing(FakeCLIProvider):
        def build_command(self, prompt, resume_session_id=None):
            return ["cli-che-non-esiste-12345", prompt]

    res = Missing().execute("x", lambda m: None, cwd=str(tmp_path))
    assert res.code == 127 and res.failed
    assert "non trovato" in res.stderr


def test_timeout_termina_il_processo(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLOW_SECONDS", "60")
    res = FakeCLIProvider("slow").execute("x", lambda m: None, cwd=str(tmp_path), timeout_seconds=1)
    assert res.timed_out and res.failed
    assert res.duration_seconds < 20
    assert not FakeCLIProvider().is_rate_limited(res)


def test_stop_durante_l_esecuzione(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_SLOW_SECONDS", "60")
    res = FakeCLIProvider("slow").execute("x", lambda m: None, cwd=str(tmp_path), should_cancel=lambda: True)
    assert res.cancelled and "[STOP]" in res.stderr
    assert res.duration_seconds < 20


def test_cli_wrapper(tmp_path, monkeypatch):
    # un wrapper innocuo: "env" con una variabile in più, poi il comando originale
    monkeypatch.setenv("CLI_WRAPPER", "env WRAPPER_CWD={cwd}")
    logs = []
    res = FakeCLIProvider("ok").execute("x", logs.append, cwd=str(tmp_path))
    assert res.code == 0
    assert f"env WRAPPER_CWD={tmp_path}" in logs[0]


def test_run_process_shell_e_codice_di_uscita(tmp_path):
    res = run_process("echo ciao && exit 3", cwd=str(tmp_path), shell=True)
    assert res.code == 3 and res.stdout.strip() == "ciao"
    res = run_process([sys.executable, "-c", "print('ok')"])
    assert res.code == 0 and res.stdout.strip() == "ok"
