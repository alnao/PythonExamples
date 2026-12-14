"""Provider via API (claude-sdk, gemini-api) e strumenti confinati nel workspace.

Nessuna chiamata alle API: Claude usa un finto query() e Gemini un finto client, ma i messaggi
e le risposte sono costruiti con i tipi veri degli SDK (i test vengono saltati se non sono installati).
"""

import asyncio
import sys

import pytest
from conftest import tasks_of

from python.agent_tools import (
    ToolError,
    WorkspaceTools,
    check_claude_tool,
    resolve_in_workspace,
)
from python.database import COMPLETED, FAILED, WAITING_CREDITS
from python.providers import ClaudeSDKProvider, CLIProviderFactory, GeminiAPIProvider
from python.single_step_runner import SingleStepRunner

# ---------- strumenti nel workspace ----------


@pytest.fixture
def tools(tmp_path):
    root = tmp_path / "ws"  # tmp_path contiene anche il database del test
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("def somma(a, b):\n    return a + b\n")
    (root / ".git").mkdir()
    logs = []
    return WorkspaceTools(root, logs.append), root, logs


def test_strumenti_base(tools):
    t, root, logs = tools
    assert t.call("list_dir", {})[0] == "src/"  # .git nascosta
    assert "return a + b" in t.call("read_file", {"path": "src/app.py"})[0]
    assert t.call("write_file", {"path": "doc/nota.md", "content": "ciao"}) == ("Scritto doc/nota.md (4 byte)", False)
    assert t.call("edit_file", {"path": "src/app.py", "old_text": "a + b", "new_text": "a + b + 0"})[1] is False
    assert "a + b + 0" in (root / "src" / "app.py").read_text()
    assert t.call("search", {"pattern": r"def \w+"})[0] == "src/app.py:1: def somma(a, b):"
    output, is_error = t.call("run_command", {"command": "echo ok && exit 2"})
    assert output.startswith("exit 2") and "ok" in output and not is_error
    assert any(line.startswith("TOOL write_file") for line in logs)


@pytest.mark.parametrize(
    "name, args",
    [
        ("read_file", {"path": "../fuori.txt"}),
        ("read_file", {"path": "/etc/passwd"}),
        ("write_file", {"path": ".git/config", "content": "x"}),
        ("edit_file", {"path": "src/app.py", "old_text": "non presente", "new_text": "x"}),
        ("run_command", {"command": "git commit -am 'x'"}),
        ("run_command", {"command": "cd sub && git -C . push origin main"}),
        ("strumento_inesistente", {}),
        ("read_file", {"percorso": "x"}),
    ],
)
def test_strumenti_rifiutati(tools, name, args):
    output, is_error = tools[0].call(name, args)
    assert is_error and output.startswith("ERRORE")


def test_link_simbolico_che_esce_dal_workspace(tmp_path):
    (tmp_path / "ws").mkdir()
    (tmp_path / "segreto.txt").write_text("no")
    (tmp_path / "ws" / "link.txt").symlink_to(tmp_path / "segreto.txt")
    with pytest.raises(ToolError):
        resolve_in_workspace(tmp_path / "ws", "link.txt")


def test_controllo_strumenti_claude(tmp_path):
    assert check_claude_tool("Write", {"file_path": str(tmp_path / "a.py")}, tmp_path) is None
    assert check_claude_tool("Read", {"file_path": "src/a.py"}, tmp_path) is None
    assert "fuori dal workspace" in check_claude_tool("Read", {"file_path": "/home/utente/.ssh/id_rsa"}, tmp_path)
    assert "fuori dal workspace" in check_claude_tool("Grep", {"pattern": "x", "path": "../.."}, tmp_path)
    assert "git" in check_claude_tool("Bash", {"command": "pytest && git push"}, tmp_path)
    assert check_claude_tool("Bash", {"command": "git status && git diff"}, tmp_path) is None


def test_factory_provider_api():
    assert isinstance(CLIProviderFactory.get_provider("claude-sdk:opus"), ClaudeSDKProvider)
    assert isinstance(CLIProviderFactory.get_provider("gemini-api:gemini-2.5-pro"), GeminiAPIProvider)


# ---------- Claude Agent SDK ----------


def claude_sdk():
    return pytest.importorskip("claude_agent_sdk")


def result_message(sdk, **fields):
    data = dict(subtype="success", duration_ms=10, duration_api_ms=8, is_error=False, num_turns=3,
                session_id="sessione-sdk", total_cost_usd=0.042, result="Fatto: creato hello.py")
    data.update(fields)
    return sdk.ResultMessage(**data)


def fake_query(*messages, raise_after=None, forever=False):
    calls = []

    async def query(*, prompt, options):
        calls.append((prompt, options))
        for message in messages:
            yield message
        if raise_after:
            raise raise_after
        while forever:
            await asyncio.sleep(0.1)

    query.calls = calls
    return query


def test_claude_sdk_opzioni_e_risultato(tmp_path, monkeypatch):
    sdk = claude_sdk()
    monkeypatch.setenv("CLAUDE_SDK_MAX_BUDGET_USD", "1.5")
    assistant = sdk.AssistantMessage(content=[sdk.TextBlock(text="Creo il file")], model="claude-opus-5-5")
    query = fake_query(assistant, result_message(sdk))
    logs = []
    res = ClaudeSDKProvider("claude-opus-5-5", query_fn=query).execute(
        "crea hello.py", logs.append, cwd=str(tmp_path), resume_session_id="vecchia")
    assert res.code == 0 and not res.failed
    assert (res.text, res.session_id, res.cost_usd) == ("Fatto: creato hello.py", "sessione-sdk", 0.042)
    prompt, options = query.calls[0]
    assert prompt == "crea hello.py"
    assert options.model == "claude-opus-5-5" and options.cwd == str(tmp_path.resolve())
    assert options.permission_mode == "acceptEdits" and options.resume == "vecchia"
    assert options.setting_sources == ["project"] and options.max_budget_usd == 1.5
    assert "Bash(git push:*)" in options.disallowed_tools
    assert any("CLAUDE: Creo il file" in line for line in logs)


def test_claude_sdk_hook_blocca_fuori_dal_workspace(tmp_path):
    claude_sdk()
    options = ClaudeSDKProvider().build_options(str(tmp_path), lambda m: None, None, [])
    matcher = options.hooks["PreToolUse"][0]
    hook = matcher.hooks[0]
    assert "Write" in matcher.matcher and "Bash" in matcher.matcher
    denied = asyncio.run(hook({"tool_name": "Write", "tool_input": {"file_path": "/etc/hosts"}}, "t1", {"signal": None}))
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"
    allowed = asyncio.run(hook({"tool_name": "Edit", "tool_input": {"file_path": "x.py"}}, "t2", {"signal": None}))
    assert allowed == {}
    git = asyncio.run(hook({"tool_name": "Bash", "tool_input": {"command": "git push"}}, "t3", {"signal": None}))
    assert git["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_claude_sdk_rate_limit_429(tmp_path):
    sdk = claude_sdk()
    error = sdk.ProcessError("Claude Code ha terminato con errore", exit_code=1)
    query = fake_query(result_message(sdk, is_error=True, api_error_status=429, result="Rate limited"), raise_after=error)
    provider = ClaudeSDKProvider(query_fn=query)
    res = provider.execute("x", lambda m: None, cwd=str(tmp_path))
    assert res.failed and provider.is_rate_limited(res)


def test_claude_sdk_errore_non_e_rate_limit(tmp_path):
    sdk = claude_sdk()
    query = fake_query(result_message(sdk, is_error=True, subtype="error_during_execution", result="boom"))
    provider = ClaudeSDKProvider(query_fn=query)
    res = provider.execute("x", lambda m: None, cwd=str(tmp_path))
    assert res.code == 1 and not provider.is_rate_limited(res)


def test_claude_sdk_tetto_di_spesa(tmp_path):
    sdk = claude_sdk()
    query = fake_query(result_message(sdk, subtype="error_max_budget_usd", result=None))
    res = ClaudeSDKProvider(query_fn=query).execute("x", lambda m: None, cwd=str(tmp_path))
    assert res.failed and "CLAUDE_SDK_MAX_BUDGET_USD" in res.stderr


def test_claude_sdk_stop_e_timeout(tmp_path):
    sdk = claude_sdk()
    res = ClaudeSDKProvider(query_fn=fake_query(forever=True)).execute(
        "x", lambda m: None, cwd=str(tmp_path), should_cancel=lambda: True)
    assert res.cancelled and "[STOP]" in res.stderr
    res = ClaudeSDKProvider(query_fn=fake_query(forever=True)).execute(
        "x", lambda m: None, cwd=str(tmp_path), timeout_seconds=1)
    assert res.timed_out and res.duration_seconds < 15
    assert sdk  # SDK presente


def test_claude_sdk_nel_runner(make_plan, tmp_path):
    sdk = claude_sdk()
    plan = make_plan(models=("claude-sdk:opus",))
    query = fake_query(result_message(sdk))
    runner = SingleStepRunner(plan, tmp_path, lambda m: None,
                              provider_factory=lambda model: ClaudeSDKProvider("opus", query_fn=query))
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == COMPLETED
    assert task.session_id == "sessione-sdk" and task.cost_usd == 0.042


def test_pacchetto_sdk_mancante(make_plan, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "claude_agent_sdk", None)  # import fallisce
    plan = make_plan(models=("claude-sdk:opus",))
    runner = SingleStepRunner(plan, tmp_path, lambda m: None)
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == FAILED
    assert "pip install claude-agent-sdk" in task.error_message


# ---------- Gemini API ----------


def genai_types():
    return pytest.importorskip("google.genai.types")


class FakeGeminiClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.models = self

    def generate_content(self, *, model, contents, config):
        self.calls.append((model, list(contents), config))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def response(types, *parts, prompt_tokens=10, output_tokens=5):
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(parts)))],
        usage_metadata=types.GenerateContentResponseUsageMetadata(
            prompt_token_count=prompt_tokens, candidates_token_count=output_tokens),
    )


def test_gemini_api_ciclo_con_strumenti(tmp_path):
    types = genai_types()
    write = types.Part(function_call=types.FunctionCall(
        id="c1", name="write_file", args={"path": "hello.py", "content": "print('ciao')\n"}))
    escape = types.Part(function_call=types.FunctionCall(id="c2", name="read_file", args={"path": "../segreto"}))
    client = FakeGeminiClient([response(types, write, escape), response(types, types.Part.from_text(text="Creato hello.py"))])
    logs = []
    res = GeminiAPIProvider("gemini-2.5-pro", client_factory=lambda: client).execute(
        "crea hello.py", logs.append, cwd=str(tmp_path))
    assert res.code == 0 and res.text == "Creato hello.py"
    assert "token 20 in / 10 out" in res.stdout
    assert (tmp_path / "hello.py").read_text() == "print('ciao')\n"
    model, contents, config = client.calls[1]
    assert model == "gemini-2.5-pro"
    assert config.automatic_function_calling.disable is True
    assert [d.name for d in config.tools[0].function_declarations][:2] == ["list_dir", "read_file"]
    # 1 prompt, 2 risposta del modello rimandata intera, 3 risultati degli strumenti
    assert [c.role for c in contents] == ["user", "model", "user"]
    results = [p.function_response for p in contents[2].parts]
    assert results[0].id == "c1" and "Scritto hello.py" in results[0].response["result"]
    assert "fuori dal workspace" in results[1].response["error"]


def test_gemini_api_quota_429_e_rate_limit(tmp_path):
    genai_types()
    from google.genai import errors

    body = {"error": {"code": 429, "message": "Resource has been exhausted", "status": "RESOURCE_EXHAUSTED"}}
    quota = errors.ClientError(429, body)
    provider = GeminiAPIProvider("gemini-2.5-flash", client_factory=lambda: FakeGeminiClient([quota]))
    res = provider.execute("x", lambda m: None, cwd=str(tmp_path))
    assert res.failed and provider.is_rate_limited(res)
    assert "RESOURCE_EXHAUSTED" in res.stderr


def test_gemini_api_limite_turni_e_stop(tmp_path, monkeypatch):
    types = genai_types()
    monkeypatch.setenv("AGENT_MAX_TURNS", "2")
    ls = types.Part(function_call=types.FunctionCall(name="list_dir", args={}))
    client = FakeGeminiClient([response(types, ls), response(types, ls)])
    res = GeminiAPIProvider(client_factory=lambda: client).execute("x", lambda m: None, cwd=str(tmp_path))
    assert res.failed and "AGENT_MAX_TURNS" in res.stderr
    res = GeminiAPIProvider(client_factory=lambda: FakeGeminiClient([])).execute(
        "x", lambda m: None, cwd=str(tmp_path), should_cancel=lambda: True)
    assert res.cancelled


def test_gemini_api_rate_limit_nel_runner(make_plan, tmp_path):
    genai_types()
    from google.genai import errors

    quota = errors.ClientError(429, {"error": {"code": 429, "message": "Quota exceeded", "status": "RESOURCE_EXHAUSTED"}})
    plan = make_plan(models=("gemini-api:gemini-2.5-flash",))
    runner = SingleStepRunner(plan, tmp_path, lambda m: None, provider_factory=lambda model: GeminiAPIProvider(
        "gemini-2.5-flash", client_factory=lambda: FakeGeminiClient([quota])))
    task = tasks_of(plan)[0]
    assert runner.run_task(task) == WAITING_CREDITS
    assert task.retry_at is not None
