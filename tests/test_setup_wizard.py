"""The setup commands, driven from outside. Nothing is started and no service is called."""

import os
import stat
import subprocess
import sys
from pathlib import Path

import pexpect

ACCOUNT = "0123456789abcdef0123456789abcdef"
TOKEN = "token-that-must-never-be-printed"
PASSWORD = "a-password-never-printed"
ENTER, DOWN, CTRL_C = "\r", "\x1b[B", "\x03"
TIMEOUT_SECONDS = 20


def start(home: Path) -> pexpect.spawn:
    environment = {"HOME": str(home), "KALAM_HOME": str(home), "PATH": os.environ["PATH"], "TERM": "xterm"}
    wizard = pexpect.spawn(
        sys.executable,
        ["-c", "import sys, kalam; sys.exit(kalam.main())", "setup", "--no-verify", "--no-start"],
        env=environment,
        encoding="utf-8",
        timeout=TIMEOUT_SECONDS,
        dimensions=(50, 160),
    )
    return wizard


def answer(wizard: pexpect.spawn, question: str, *keys: str) -> str:
    wizard.expect(question)
    shown = (wizard.before or "") + (wizard.after or "")
    wizard.expect(r"\S")
    for key in keys:
        wizard.send(key)
    return shown


def finish(wizard: pexpect.spawn) -> tuple[int | None, str]:
    wizard.expect(pexpect.EOF)
    wizard.close()
    return wizard.exitstatus, wizard.before or ""


def test_wizard_saves_privately_keeps_values_and_cancels_cleanly(tmp_path: Path):
    settings = tmp_path / ".env"

    cancelled = start(tmp_path)
    answer(cancelled, "Account id", ACCOUNT, ENTER)
    answer(cancelled, "API token", CTRL_C)
    status, text = finish(cancelled)
    assert status == 1
    assert "Nothing was saved" in text
    assert not settings.exists()

    first = start(tmp_path)
    shown = answer(first, "Account id", ACCOUNT, ENTER)
    shown += answer(first, "API token", TOKEN, ENTER)
    for question in ("Embedding model", "Language model", "Language most", "Database"):
        shown += answer(first, question, ENTER)
    shown += answer(first, "Open it from", DOWN, ENTER)
    shown += answer(first, "Host name people open", "kalam.example.com", ENTER)
    shown += answer(first, "Protection", ENTER)
    shown += answer(first, "Password", DOWN, ENTER)
    shown += answer(first, "New password", PASSWORD, ENTER)
    for question in ("Use these ports", "Load the samples", "Save the settings"):
        shown += answer(first, question, ENTER)
    status, text = finish(first)
    assert status == 0, text
    saved = settings.read_text()
    assert stat.S_IMODE(settings.stat().st_mode) == 0o600
    assert f"CLOUDFLARE_API_TOKEN='{TOKEN}'" in saved
    assert "KALAM_PUBLIC_HOST='kalam.example.com'" in saved
    assert TOKEN not in shown + text
    assert PASSWORD not in shown + text

    settings.write_text(saved + "MY_OWN_LINE='kept'\n")
    again = start(tmp_path)
    for question in (
        "Account id", "API token", "Embedding model", "Language model", "Language most", "Database",
        "Open it from", "Host name people open", "Protection", "Password", "Use these ports",
        "Save the settings",
    ):  # fmt: skip
        answer(again, question, ENTER)
    status, text = finish(again)
    assert status == 0, text
    kept = settings.read_text()
    assert set(saved.splitlines()) <= set(kept.splitlines())
    assert "MY_OWN_LINE='kept'" in kept


ANOTHER_LIBRARY = """#!/bin/sh
echo "$@" >> "$DOCKER_LOG"
case "$*" in
  "compose version --short") echo 2.40.0 ;;
  "compose ls"*) echo "[]" ;;
  "volume inspect"*) echo another-home ;;
esac
"""


def kalam(home: Path, *arguments: str, **environment: str) -> subprocess.CompletedProcess[str]:
    program = [sys.executable, "-c", "import sys, kalam; sys.exit(kalam.main())", *arguments]
    base = {"HOME": str(home.parent), "KALAM_HOME": str(home), "PATH": os.environ["PATH"]}
    return subprocess.run(program, env={**base, **environment}, check=False, capture_output=True, text=True)


def test_setup_and_uninstall_leave_the_files_of_others_alone(tmp_path: Path):
    credentials = {"CLOUDFLARE_ACCOUNT_ID": ACCOUNT, "CLOUDFLARE_API_TOKEN": TOKEN}
    project = tmp_path / "project"
    project.mkdir()
    theirs = {".env": "DATABASE_URL=postgresql://them@db/shop\n", "compose.yaml": "services: {}\n"}
    for name, text in theirs.items():
        (project / name).write_text(text)
    link = tmp_path / "link"
    link.symlink_to(tmp_path / "elsewhere")

    for home in (project, link):
        for command in (
            ("setup", "--yes", "--no-verify", "--no-start"),
            ("uninstall", "--delete-data", "--yes"),
        ):
            assert kalam(home, *command, **credentials).returncode != 0
    assert {path.name: path.read_text() for path in project.iterdir()} == theirs
    assert not (tmp_path / "elsewhere").exists()


def test_the_docker_volumes_of_another_home_are_never_used_or_deleted(tmp_path: Path):
    home, tools, log = tmp_path / "home", tmp_path / "bin", tmp_path / "docker.log"
    tools.mkdir()
    (tools / "docker").write_text(ANOTHER_LIBRARY)
    (tools / "docker").chmod(0o755)
    environment = {
        "CLOUDFLARE_ACCOUNT_ID": ACCOUNT,
        "CLOUDFLARE_API_TOKEN": TOKEN,
        "DATABASE_URL": "postgresql://them@db/shop",
        "PATH": f"{tools}:{os.environ['PATH']}",
        "DOCKER_LOG": str(log),
    }
    saved = kalam(home, "setup", "--yes", "--no-verify", "--no-start", **environment)
    assert saved.returncode == 0, saved.stderr
    assert "them@db" not in (home / ".env").read_text()

    for command in (("setup", "--yes", "--no-verify"), ("start",), ("uninstall", "--delete-data", "--yes")):
        refused = kalam(home, *command, **environment)
        assert refused.returncode != 0
        assert "was not made from this folder" in refused.stdout
    assert (home / ".env").exists()
    called = log.read_text()
    assert " up " not in called and " down " not in called and "volume rm" not in called
