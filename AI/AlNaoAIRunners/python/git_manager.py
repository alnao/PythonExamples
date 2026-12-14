"""Operazioni git sul workspace del piano.

I comandi passano da self.runner (per default subprocess): i test usano un runner finto e
verificano la logica senza eseguire git.
"""

import os
import re
import shlex
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from python.config import settings
from python.process import format_command


class GitError(Exception):
    pass


GIT_URL = re.compile(r"^(https?|ssh|git|file)://\S+$|^[\w.-]+@[\w.-]+:\S+$")
GITHUB_SHORT = re.compile(r"^[\w.-]+/[\w.-]+$")  # utente/repo
CLONE_OPTIONS_WITH_VALUE = {
    "-b", "--branch", "--depth", "-o", "--origin", "-c", "--config", "--reference", "--template",
    "-j", "--jobs", "--filter", "--separate-git-dir", "-u", "--upload-pack", "--shallow-since",
}


def normalize_repo_url(value: str | None) -> str:
    """URL del repository, accettando anche i comandi copiati da GitHub.

    - "gh repo clone utente/repo" (pulsante "Code" di GitHub, scheda GitHub CLI) -> https://github.com/utente/repo.git
    - "git clone <url> [cartella]" -> <url>
    - URL https://, ssh://, git://, file://, git@host:percorso o percorso assoluto -> invariato
    Altrimenti ValueError con un messaggio che spiega il formato atteso.
    """
    original = (value or "").strip()
    url = original
    parts = url.split()
    if parts[:3] == ["gh", "repo", "clone"] or parts[:2] == ["git", "clone"]:
        args = parts[3:] if parts[0] == "gh" else parts[2:]
        positional, skip = [], False
        for arg in args:
            if skip:
                skip = False
            elif arg == "--":
                break  # dopo "--" ci sono solo le opzioni di git (gh repo clone)
            elif arg in CLONE_OPTIONS_WITH_VALUE:
                skip = True
            elif not arg.startswith("-"):
                positional.append(arg)
        if not positional:
            raise ValueError(f"Nel comando '{original}' manca il repository")
        url = positional[0]
        if parts[0] == "gh" and GITHUB_SHORT.match(url):
            url = f"https://github.com/{url.removesuffix('.git')}.git"
    if GIT_URL.match(url) or (Path(url).is_absolute() and " " not in url):
        return url
    raise ValueError(
        f"URL del repository non valido: '{original}'. Esempi validi: https://github.com/utente/repo.git, "
        "git@github.com:utente/repo.git, file:///percorso/repo.git (o il comando 'gh repo clone utente/repo')"
    )


def run_command(cmd: list[str], env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False, env=env, timeout=600)


class GitManager:
    def __init__(
        self,
        repo_url: str,
        workspace_dir: Path | str,
        log_cb: Callable[[str], None],
        runner: Callable[..., subprocess.CompletedProcess] = run_command,
    ):
        cfg = settings()
        self.repo_url = repo_url
        self.workspace_dir = str(workspace_dir)
        self.log_cb = log_cb
        self.runner = runner
        self.ssh_key = cfg.git_ssh_key_path
        self.user_name = cfg.git_user_name
        self.user_email = cfg.git_user_email
        # con una chiave SSH un URL https di GitHub diventa SSH (le credenziali https non servono)
        if self.ssh_key and self.repo_url.startswith("https://github.com/"):
            self.repo_url = self.repo_url.replace("https://github.com/", "git@github.com:")

    # ---------- esecuzione ----------

    def _env(self) -> dict:
        env = os.environ.copy()
        if self.ssh_key:
            # accept-new: accetta un host nuovo ma rifiuta una chiave host cambiata
            # (prima StrictHostKeyChecking=no accettava anche una chiave diversa)
            env["GIT_SSH_COMMAND"] = f"ssh -i {shlex.quote(self.ssh_key)} -o StrictHostKeyChecking=accept-new"
        return env

    def _git(self, *args: str, check: bool = True, in_workspace: bool = True) -> subprocess.CompletedProcess:
        cmd = ["git", "-C", self.workspace_dir, *args] if in_workspace else ["git", *args]
        self.log_cb(f"EXEC CMD: {format_command(cmd)}")
        result = self.runner(cmd, env=self._env())
        if result.stdout and result.stdout.strip():
            self.log_cb(f"STDOUT: {result.stdout.strip()}")
        if result.stderr and result.stderr.strip():
            self.log_cb(f"STDERR: {result.stderr.strip()}")
        if check and result.returncode != 0:
            raise GitError(f"git {' '.join(args)} fallito (codice {result.returncode}): {(result.stderr or '').strip()}")
        return result

    # ---------- stato ----------

    def has_repo(self) -> bool:
        return os.path.isdir(os.path.join(self.workspace_dir, ".git"))

    def local_branch_exists(self, branch: str) -> bool:
        return self._git("rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0

    def remote_branch_exists(self, branch: str) -> bool:
        result = self._git("ls-remote", "--heads", "origin", branch, check=False)
        # confronto esatto: prima "test" risultava esistente se esisteva "test-2"
        return any(line.split("\t")[-1].strip() == f"refs/heads/{branch}" for line in (result.stdout or "").splitlines())

    def current_branch(self) -> str:
        return self._git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()

    def head(self) -> str:
        return self._git("rev-parse", "HEAD").stdout.strip()

    def has_uncommitted_changes(self) -> bool:
        return bool(self._git("status", "--porcelain").stdout.strip())

    # ---------- preparazione del workspace ----------

    def clone_or_pull(self, branch: str) -> None:
        """Clona il main branch o, se il clone esiste, lo aggiorna."""
        if not self.has_repo():
            if os.path.exists(self.workspace_dir):
                self.log_cb(f"Il workspace esiste ma non è un repository git: lo cancello ({self.workspace_dir})")
                shutil.rmtree(self.workspace_dir)
            self._git("clone", "-b", branch, self.repo_url, self.workspace_dir, in_workspace=False)
            self._git("config", "user.name", self.user_name)
            self._git("config", "user.email", self.user_email)
        else:
            self._git("remote", "set-url", "origin", self.repo_url)
            self._git("fetch", "origin")
            self._git("checkout", branch)
            self._git("pull", "origin", branch)

    def setup_work_branch(self, main_branch: str, work_branch: str) -> None:
        """Porta il workspace sul work branch, allineato con il main branch.

        - esiste in locale: checkout (prima si provava "checkout -b" se non era sul remoto,
          cioè sempre con il push disattivato, e la ripresa del piano falliva);
        - esiste solo sul remoto: checkout che lo traccia;
        - non esiste: viene creato dal main branch;
        poi, se il main branch è più avanti, viene unito nel work branch.
        """
        self._git("fetch", "origin")
        if self.local_branch_exists(work_branch):
            self.log_cb(f"Il work branch '{work_branch}' esiste in locale: checkout")
            self._git("checkout", work_branch)
            if self.remote_branch_exists(work_branch):
                self._git("pull", "--no-rebase", "origin", work_branch)
        elif self.remote_branch_exists(work_branch):
            self.log_cb(f"Il work branch '{work_branch}' esiste solo sul remoto: checkout con tracking")
            self._git("checkout", "-b", work_branch, f"origin/{work_branch}")
        else:
            self.log_cb(f"Il work branch '{work_branch}' non esiste: lo creo da '{main_branch}'")
            self._git("checkout", "-b", work_branch)
            return

        behind = int(self._git("rev-list", f"HEAD..origin/{main_branch}", "--count").stdout.strip() or 0)
        if behind > 0:
            self.log_cb(f"Il work branch è indietro di {behind} commit rispetto a '{main_branch}': merge")
            self._git("merge", f"origin/{main_branch}", "-m", f"Merge {main_branch} into {work_branch}")
        else:
            self.log_cb(f"Il work branch è allineato o avanti rispetto a '{main_branch}': nessuna azione")

    def resume_work_branch(self, work_branch: str) -> None:
        """Ripresa di un piano interrotto: resta sul work branch senza pull né merge.

        Le modifiche non ancora committate del task interrotto restano nel workspace:
        l'agente riparte dallo stato del file system.
        """
        if self.current_branch() != work_branch:
            self._git("checkout", work_branch)
        if self.has_uncommitted_changes():
            self.log_cb("Nel workspace ci sono modifiche non committate del task interrotto: vengono mantenute")

    # ---------- commit e push ----------

    def commit_step(self, message: str) -> str | None:
        """Commit di tutte le modifiche; restituisce l'hash o None se non c'era nulla da committare."""
        self._git("add", "-A")
        staged = self._git("diff", "--cached", "--name-status").stdout.strip()
        if not staged:
            self.log_cb("Nessuna modifica da committare")
            return None
        self.log_cb(f"File nel commit:\n{staged}")
        self._git("commit", "-m", message)
        return self.head()

    def diff_name_status(self, base_ref: str) -> str:
        result = self._git("diff", base_ref, "HEAD", "--name-status", check=False)
        return result.stdout.strip() if result.returncode == 0 else ""

    def push(self, branch: str) -> None:
        self._git("push", "origin", branch)
