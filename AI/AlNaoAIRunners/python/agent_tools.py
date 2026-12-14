"""Strumenti dei provider via API, confinati nel workspace del piano.

Le CLI (claude, gemini, copilot...) hanno i propri strumenti per leggere e modificare i file.
Con le API (Gemini API) gli strumenti li fornisce il runner: questo modulo li implementa una
volta sola, con gli stessi controlli per tutti i provider:
- ogni percorso deve stare dentro il workspace (niente "../", percorsi assoluti esterni, link
  simbolici che escono) e la cartella .git non si tocca;
- i comandi git che modificano il repository sono vietati (i commit li fa il runner);
- i comandi passano da run_process, con timeout, stop dall'interfaccia e CLI_WRAPPER.

check_claude_tool() applica gli stessi controlli agli strumenti di Claude (Agent SDK).
"""

import re
from collections.abc import Callable
from pathlib import Path

from python.config import settings
from python.process import run_process, wrap_command
from python.text_utils import tail

GIT_WRITE = re.compile(
    r"\bgit\b(\s+-C\s+\S+)?\s+(commit|push|pull|merge|rebase|reset|checkout|switch|tag|cherry-pick|revert|stash|clean|am|apply)\b"
)
MAX_READ_BYTES = 2_000_000
MAX_SEARCH_RESULTS = 100


class ToolError(Exception):
    pass


def resolve_in_workspace(root: Path, path: str) -> Path:
    """Percorso dentro il workspace (relativo al workspace o assoluto), altrimenti ToolError."""
    root = Path(root).resolve()
    candidate = Path(path or ".").expanduser()
    resolved = (candidate if candidate.is_absolute() else root / candidate).resolve()
    if resolved != root and root not in resolved.parents:
        raise ToolError(f"percorso fuori dal workspace: {path}")
    if ".git" in resolved.relative_to(root).parts:
        raise ToolError("la cartella .git non si legge né si modifica: i commit li fa il runner")
    return resolved


def check_claude_tool(tool_name: str, tool_input: dict, root: Path) -> str | None:
    """Motivo per cui vietare uno strumento di Claude (Agent SDK), oppure None se è consentito."""
    for key in ("file_path", "path", "notebook_path"):
        value = tool_input.get(key)
        if isinstance(value, str) and value:
            try:
                resolve_in_workspace(root, value)
            except ToolError as e:
                return str(e)
    if tool_name == "Bash" and GIT_WRITE.search(str(tool_input.get("command", ""))):
        return "comandi git che modificano il repository vietati: i commit li fa il runner"
    return None


# dichiarazioni in JSON Schema, valide per il function calling di Gemini (e di altre API)
DECLARATIONS = [
    {
        "name": "list_dir",
        "description": "Elenca file e cartelle (le cartelle finiscono con /) di una cartella del workspace.",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "cartella relativa al workspace, default ."}},
        },
    },
    {
        "name": "read_file",
        "description": "Legge un file di testo del workspace, opzionalmente da una riga per un numero di righe.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "offset": {"type": "integer", "description": "prima riga da leggere (da 1)"},
                "limit": {"type": "integer", "description": "numero massimo di righe (default 2000)"},
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Crea o sovrascrive un file del workspace con il contenuto indicato (crea le cartelle).",
        "parameters": {
            "type": "object",
            "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"],
        },
    },
    {
        "name": "edit_file",
        "description": "Sostituisce in un file il testo old_text (che deve comparire una sola volta) con new_text.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "old_text": {"type": "string"},
                "new_text": {"type": "string"},
            },
            "required": ["path", "old_text", "new_text"],
        },
    },
    {
        "name": "search",
        "description": "Cerca un'espressione regolare nei file di testo del workspace; restituisce file:riga: testo.",
        "parameters": {
            "type": "object",
            "properties": {
                "pattern": {"type": "string"},
                "path": {"type": "string", "description": "cartella in cui cercare, default ."},
            },
            "required": ["pattern"],
        },
    },
    {
        "name": "run_command",
        "description": (
            "Esegue un comando di shell nel workspace (test, build, linter) e restituisce codice di uscita "
            "e output. Vietati i comandi git che modificano il repository."
        ),
        "parameters": {
            "type": "object",
            "properties": {"command": {"type": "string"}},
            "required": ["command"],
        },
    },
]


class WorkspaceTools:
    def __init__(
        self,
        root: Path | str,
        log_cb: Callable[[str], None],
        should_cancel: Callable[[], bool] | None = None,
        remaining_seconds: Callable[[], float | None] | None = None,
    ):
        self.root = Path(root).resolve()
        self.log_cb = log_cb
        self.should_cancel = should_cancel
        self.remaining_seconds = remaining_seconds or (lambda: None)

    def call(self, name: str, args: dict) -> tuple[str, bool]:
        """Esegue lo strumento; restituisce (risultato, è_un_errore). Gli errori tornano al modello."""
        method = getattr(self, f"tool_{name}", None)
        if method is None:
            return f"ERRORE: strumento sconosciuto '{name}'", True
        short = ", ".join(f"{k}={str(v)[:80]!r}" for k, v in args.items() if k != "content")
        self.log_cb(f"TOOL {name}({short})")
        try:
            return method(**args), False
        except ToolError as e:
            self.log_cb(f"TOOL {name} rifiutato: {e}")
            return f"ERRORE: {e}", True
        except TypeError as e:
            return f"ERRORE: argomenti non validi per {name}: {e}", True
        except OSError as e:
            return f"ERRORE: {e}", True

    def _rel(self, path: Path) -> str:
        return str(path.relative_to(self.root)) or "."

    def tool_list_dir(self, path: str = ".") -> str:
        folder = resolve_in_workspace(self.root, path)
        if not folder.is_dir():
            raise ToolError(f"non è una cartella: {path}")
        entries = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name))
        names = [f"{p.name}/" if p.is_dir() else p.name for p in entries if p.name != ".git"]
        return "\n".join(names) or "(cartella vuota)"

    def tool_read_file(self, path: str, offset: int = 1, limit: int = 2000) -> str:
        file = resolve_in_workspace(self.root, path)
        if not file.is_file():
            raise ToolError(f"file inesistente: {path}")
        if file.stat().st_size > MAX_READ_BYTES:
            raise ToolError(f"file troppo grande ({file.stat().st_size} byte): leggerne una parte con offset e limit")
        lines = file.read_text(encoding="utf-8", errors="replace").splitlines()
        start = max(1, int(offset)) - 1
        chunk = lines[start : start + max(1, int(limit))]
        header = f"[{self._rel(file)}: righe {start + 1}-{start + len(chunk)} di {len(lines)}]"
        return header + "\n" + "\n".join(chunk)

    def tool_write_file(self, path: str, content: str) -> str:
        file = resolve_in_workspace(self.root, path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")
        return f"Scritto {self._rel(file)} ({len(content.encode('utf-8'))} byte)"

    def tool_edit_file(self, path: str, old_text: str, new_text: str) -> str:
        file = resolve_in_workspace(self.root, path)
        if not file.is_file():
            raise ToolError(f"file inesistente: {path}")
        text = file.read_text(encoding="utf-8")
        count = text.count(old_text) if old_text else 0
        if count != 1:
            raise ToolError(f"old_text compare {count} volte in {path}: deve comparire esattamente una volta")
        file.write_text(text.replace(old_text, new_text), encoding="utf-8")
        return f"Modificato {self._rel(file)}"

    def tool_search(self, pattern: str, path: str = ".") -> str:
        folder = resolve_in_workspace(self.root, path)
        try:
            regex = re.compile(pattern)
        except re.error as e:
            raise ToolError(f"espressione regolare non valida: {e}") from e
        results = []
        files = [folder] if folder.is_file() else sorted(p for p in folder.rglob("*") if p.is_file())
        for file in files:
            if ".git" in file.relative_to(self.root).parts or file.stat().st_size > MAX_READ_BYTES:
                continue
            data = file.read_bytes()
            if b"\0" in data[:4096]:
                continue  # file binario
            for number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), start=1):
                if regex.search(line):
                    results.append(f"{self._rel(file)}:{number}: {line.strip()[:200]}")
                    if len(results) >= MAX_SEARCH_RESULTS:
                        return "\n".join(results) + f"\n[... fermato a {MAX_SEARCH_RESULTS} risultati]"
        return "\n".join(results) or "Nessun risultato"

    def tool_run_command(self, command: str) -> str:
        if GIT_WRITE.search(command):
            raise ToolError("comandi git che modificano il repository vietati: i commit li fa il runner")
        cfg = settings()
        timeout = cfg.agent_command_timeout_seconds
        remaining = self.remaining_seconds()
        if remaining is not None:
            timeout = max(1, min(timeout, int(remaining)))
        cwd = str(self.root)
        if cfg.cli_wrapper:
            result = run_process(wrap_command(["sh", "-c", command], cwd), cwd=cwd, timeout_seconds=timeout,
                                 should_cancel=self.should_cancel)
        else:
            result = run_process(command, cwd=cwd, shell=True, timeout_seconds=timeout, should_cancel=self.should_cancel)
        output = tail(f"{result.stdout}\n{result.stderr}".strip(), 200)
        return f"exit {result.code}" + (" (timeout)" if result.timed_out else "") + f"\n{output}"
