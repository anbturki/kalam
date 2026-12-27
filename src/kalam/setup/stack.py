import json
import os
import shutil
import subprocess
from collections.abc import Mapping
from importlib.metadata import version
from pathlib import Path

from kalam.config import RESOURCES, SETTINGS_NAME, in_source_checkout
from kalam.setup.envfile import replace_file
from kalam.setup.home import COMPOSE_NAME
from kalam.setup.settings import BY_NAME, DEFAULT_PROJECT, HOME_ID_VAR, PROJECT_VAR

COMPOSE_MODE = 0o644
VOLUMES = ("kalam-pgdata", "kalam-data")
DATABASE_VOLUME = VOLUMES[0]
HOME_LABEL = "com.aliturki.kalam.home"
LOG_LINES = 30
MIN_COMPOSE = (2, 24)


class DockerError(RuntimeError):
    pass


def package_version() -> str:
    return version("kalam")


def clean_environment() -> dict[str, str]:
    return {
        name: value
        for name, value in os.environ.items()
        if name not in BY_NAME and not name.startswith("COMPOSE_")
    }


def docker(*arguments: str) -> subprocess.CompletedProcess[str]:
    if shutil.which("docker") is None:
        raise DockerError("Docker is not installed: https://docs.docker.com/get-started/get-docker/")
    return subprocess.run(
        ["docker", *arguments], check=False, capture_output=True, text=True, env=clean_environment()
    )


def require_docker() -> None:
    if docker("info", "--format", "{{.ServerVersion}}").returncode != 0:
        raise DockerError("Docker is installed but not running: start it and try again")
    found = docker("compose", "version", "--short").stdout.strip().lstrip("v")
    numbers = tuple(int(part) for part in found.split(".")[:2] if part.isdigit())
    if numbers < MIN_COMPOSE:
        wanted = ".".join(map(str, MIN_COMPOSE))
        raise DockerError(f"Docker Compose {wanted} or newer is needed, found {found or 'none'}")


class Stack:
    def __init__(self, home: Path, values: Mapping[str, str]) -> None:
        self.home = home
        self.values = values
        self.project = values.get(PROJECT_VAR) or DEFAULT_PROJECT
        self.file = home / COMPOSE_NAME

    def arguments(self, *arguments: str) -> list[str]:
        return [
            "compose", "--project-name", self.project, "--file", str(self.file),
            "--env-file", str(self.home / SETTINGS_NAME), *arguments,
        ]  # fmt: skip

    def install_file(self) -> None:
        if not in_source_checkout():
            replace_file(self.file, (RESOURCES / COMPOSE_NAME).read_text(encoding="utf-8"), COMPOSE_MODE)

    def is_taken_by_another(self) -> bool:
        listed = docker("compose", "ls", "--all", "--format", "json")
        if listed.returncode != 0:
            return False
        files = {
            entry["Name"]: entry["ConfigFiles"].split(",") for entry in json.loads(listed.stdout or "[]")
        }
        return self.project in files and str(self.file) not in files[self.project]

    def has_database_volume(self) -> bool:
        return docker("volume", "inspect", f"{self.project}_{DATABASE_VOLUME}").returncode == 0

    def volume_of_another(self) -> str | None:
        """A volume this project name would use that a different Kalam home, or something else, made."""
        label = f'{{{{index .Labels "{HOME_LABEL}"}}}}'
        for name in VOLUMES:
            volume = f"{self.project}_{name}"
            found = docker("volume", "inspect", "--format", label, volume)
            owner = found.stdout.strip()
            if found.returncode == 0 and (not owner or owner != self.values.get(HOME_ID_VAR)):
                return volume
        return None

    def own_volumes(self) -> list[str]:
        home_id = self.values.get(HOME_ID_VAR)
        if not home_id:
            return []
        listed = docker("volume", "ls", "--filter", f"label={HOME_LABEL}={home_id}", "--format", "{{.Name}}")
        if listed.returncode != 0:
            raise DockerError(listed.stderr.strip())
        return listed.stdout.split()

    def published_ports(self) -> set[int]:
        listed = docker(
            "ps",
            "--filter",
            f"label=com.docker.compose.project={self.project}",
            "--format",
            "{{json .Ports}}",
        )
        if self.is_taken_by_another():
            return set()
        texts = [json.loads(line) for line in listed.stdout.splitlines() if line]
        return {
            int(part.partition("->")[0].rpartition(":")[2])
            for text in texts
            for part in text.split(", ")
            if "->" in part
        }

    def up(self) -> None:
        build = ["--build"] if in_source_checkout() else []
        started = subprocess.run(
            ["docker", *self.arguments("up", "--detach", "--wait", "--remove-orphans", *build)],
            check=False,
            env=clean_environment(),
        )
        if started.returncode == 0:
            return
        logs = docker(*self.arguments("logs", "--no-color", "--tail", str(LOG_LINES), "migrate", "api"))
        raise DockerError(f"the containers did not start\n{self.without_secrets(logs.stdout.strip())}")

    def without_secrets(self, text: str) -> str:
        for name, value in self.values.items():
            if value and name in BY_NAME and BY_NAME[name].secret:
                text = text.replace(value, "***")
        return text

    def down(self) -> None:
        stopped = docker(*self.arguments("down", "--remove-orphans"))
        if stopped.returncode != 0:
            raise DockerError(stopped.stderr.strip())

    def delete_volumes(self, volumes: list[str]) -> None:
        if not volumes:
            return
        removed = docker("volume", "rm", *volumes)
        if removed.returncode != 0:
            raise DockerError(removed.stderr.strip())
