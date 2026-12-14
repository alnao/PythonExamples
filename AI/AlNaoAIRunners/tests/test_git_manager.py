"""GitManager con un runner finto: si verifica quali comandi git verrebbero eseguiti (git non viene lanciato)."""

import subprocess

import pytest

from python.git_manager import GitError, GitManager, normalize_repo_url

WS = "/ws"


class FakeRunner:
    def __init__(self, rules=()):
        self.rules = list(rules)  # (sotto-comando come tupla, returncode, stdout)
        self.commands = []
        self.envs = []

    def __call__(self, cmd, env=None):
        self.commands.append(cmd)
        self.envs.append(env)
        args = tuple(cmd[3:]) if cmd[:3] == ["git", "-C", WS] else tuple(cmd[1:])
        for prefix, code, stdout in self.rules:
            if args[: len(prefix)] == prefix:
                return subprocess.CompletedProcess(cmd, code, stdout, "errore" if code else "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def subcommands(self):
        return [tuple(c[3:]) for c in self.commands if c[:3] == ["git", "-C", WS]]


def manager(runner, url="https://github.com/alnao/repo.git"):
    return GitManager(url, WS, lambda m: None, runner=runner)


def test_work_branch_esistente_in_locale_fa_checkout_non_checkout_b():
    # era il bug della ripresa: branch locale non pushato -> "checkout -b" -> errore -> piano FAILED
    runner = FakeRunner([
        (("rev-parse", "--verify", "--quiet", "refs/heads/lavoro"), 0, "abc"),
        (("ls-remote",), 0, ""),
        (("rev-list",), 0, "0"),
    ])
    manager(runner).setup_work_branch("main", "lavoro")
    cmds = runner.subcommands()
    assert ("checkout", "lavoro") in cmds
    assert not any(c[:2] == ("checkout", "-b") for c in cmds)
    assert not any(c[0] == "pull" for c in cmds)  # non esiste sul remoto: niente pull


def test_work_branch_solo_remoto_e_merge_del_main():
    runner = FakeRunner([
        (("rev-parse", "--verify"), 1, ""),
        (("ls-remote",), 0, "abc123\trefs/heads/lavoro\n"),
        (("rev-list",), 0, "2"),
    ])
    manager(runner).setup_work_branch("main", "lavoro")
    cmds = runner.subcommands()
    assert ("checkout", "-b", "lavoro", "origin/lavoro") in cmds
    assert ("merge", "origin/main", "-m", "Merge main into lavoro") in cmds


def test_work_branch_nuovo():
    runner = FakeRunner([(("rev-parse", "--verify"), 1, ""), (("ls-remote",), 0, "")])
    manager(runner).setup_work_branch("main", "lavoro")
    assert ("checkout", "-b", "lavoro") in runner.subcommands()
    assert not any(c[0] == "merge" for c in runner.subcommands())


def test_ls_remote_confronto_esatto():
    # prima "test" risultava esistente se esisteva "test-2"
    runner = FakeRunner([(("ls-remote",), 0, "abc\trefs/heads/test-2\n")])
    assert manager(runner).remote_branch_exists("test") is False
    runner = FakeRunner([(("ls-remote",), 0, "abc\trefs/heads/test\n")])
    assert manager(runner).remote_branch_exists("test") is True


def test_commit_senza_modifiche_non_committa():
    runner = FakeRunner([(("diff", "--cached"), 0, "")])
    assert manager(runner).commit_step("msg") is None
    assert not any(c[0] == "commit" for c in runner.subcommands())


def test_commit_con_modifiche_restituisce_l_hash():
    runner = FakeRunner([(("diff", "--cached"), 0, "M\tfile.py"), (("rev-parse", "HEAD"), 0, "deadbeef\n")])
    assert manager(runner).commit_step("runner: passo 1") == "deadbeef"
    assert ("commit", "-m", "runner: passo 1") in runner.subcommands()


def test_errore_git_solleva_eccezione_con_messaggio():
    runner = FakeRunner([(("push",), 1, "")])
    with pytest.raises(GitError, match="push"):
        manager(runner).push("lavoro")


def test_resume_non_fa_pull_ne_merge():
    runner = FakeRunner([(("rev-parse", "--abbrev-ref"), 0, "main\n"), (("status",), 0, " M file.py\n")])
    manager(runner).resume_work_branch("lavoro")
    cmds = runner.subcommands()
    assert ("checkout", "lavoro") in cmds
    assert not any(c[0] in ("pull", "merge", "fetch") for c in cmds)


def test_chiave_ssh(monkeypatch):
    monkeypatch.setenv("GIT_SSH_KEY_PATH", "/home/utente/.ssh/id runner")
    runner = FakeRunner()
    git = manager(runner)
    assert git.repo_url == "git@github.com:alnao/repo.git"  # https -> ssh con la chiave
    git.push("lavoro")
    ssh = runner.envs[0]["GIT_SSH_COMMAND"]
    assert "StrictHostKeyChecking=accept-new" in ssh
    assert "'/home/utente/.ssh/id runner'" in ssh


@pytest.mark.parametrize(
    "value, expected",
    [
        # il caso reale: comando copiato dal pulsante "Code" di GitHub (scheda GitHub CLI)
        ("gh repo clone alnao/AngularReactNodeExamples", "https://github.com/alnao/AngularReactNodeExamples.git"),
        ("gh repo clone alnao/repo.git cartella -- --depth 1", "https://github.com/alnao/repo.git"),
        ("gh repo clone https://github.com/alnao/repo", "https://github.com/alnao/repo"),
        ("git clone -b main --depth 1 git@github.com:alnao/repo.git cartella", "git@github.com:alnao/repo.git"),
        ("  https://github.com/alnao/repo.git ", "https://github.com/alnao/repo.git"),
        ("ssh://git@host:2222/repo.git", "ssh://git@host:2222/repo.git"),
        ("file:///tmp/runner-demo/repo.git", "file:///tmp/runner-demo/repo.git"),
        ("/tmp/runner-demo/repo.git", "/tmp/runner-demo/repo.git"),
    ],
)
def test_normalize_repo_url(value, expected):
    assert normalize_repo_url(value) == expected


@pytest.mark.parametrize("value", ["", "alnao/repo", "github.com/alnao/repo", "gh repo clone", "repo con spazi"])
def test_normalize_repo_url_non_valido(value):
    with pytest.raises(ValueError, match="repository"):
        normalize_repo_url(value)
