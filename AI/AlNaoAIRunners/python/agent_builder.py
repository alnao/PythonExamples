"""Composizione del prompt: identità dell'agente (agents/<nome>.md) + contesto + vincoli + task."""

from pathlib import Path

from python.config import settings

DEFAULT_AGENT = "DefaultAgent"


class AgentContextBuilder:
    def __init__(self, agents_dir: Path | None = None):
        self.agents_dir = Path(agents_dir) if agents_dir else settings().agents_dir

    def available_agents(self) -> list[str]:
        """Agenti disponibili: un file .md per agente nella cartella agents/ (DefaultAgent per primo)."""
        names = sorted(p.stem for p in self.agents_dir.glob("*.md")) if self.agents_dir.is_dir() else []
        if DEFAULT_AGENT in names:
            names.remove(DEFAULT_AGENT)
        return [DEFAULT_AGENT, *names]

    def load_agent(self, name: str) -> str:
        path = self.agents_dir / f"{name}.md"
        # solo file direttamente dentro agents/ (il nome arriva dal database)
        if path.parent.resolve() != self.agents_dir.resolve() or not path.is_file():
            return ""
        return path.read_text(encoding="utf-8").strip()

    def build_prompt(self, agent_name: str, user_prompt: str, work_logs_dir: Path, workspace_dir: Path) -> str:
        agent_name = agent_name or DEFAULT_AGENT
        identity = self.load_agent(agent_name) or self.load_agent(DEFAULT_AGENT)
        context_files = sorted(Path(work_logs_dir).glob("*.md")) if Path(work_logs_dir).is_dir() else []
        if context_files:
            context = "Context: leggi questi file per sapere cosa hanno fatto i task precedenti:\n" + "\n".join(
                f" - {p.resolve()}" for p in context_files
            )
        else:
            context = "Context: questo è il primo task del piano, non ci sono file dei task precedenti."

        return f"""Header: {agent_name}
{identity}

{context}

Cartella di lavoro: {Path(workspace_dir).resolve()}
Important: hai il permesso e gli strumenti per modificare direttamente i file nella cartella di lavoro.
Important: non eseguire mai comandi git che modificano il repository (commit, push, pull, merge,
reset, checkout): i commit li fa il runner. Non uscire mai dalla cartella di lavoro.
Constraint: se non riesci a completare il task, scrivi 'STOP_FAILURE' nella risposta.

Task: {user_prompt}
"""

    @staticmethod
    def fix_prompt(base_prompt: str, attempt: int, max_attempts: int, command: str, output: str) -> str:
        """Prompt del tentativo di correzione dopo una validazione fallita."""
        return f"""{base_prompt}

Validazione fallita (tentativo di correzione {attempt} di {max_attempts}).
Comando di validazione: {command}
Ultime 100 righe dell'output:
{output}

Correggi il codice in modo che il comando di validazione termini senza errori.
"""
