import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

from dotenv import dotenv_values

from kalam.setup.settings import BY_NAME, SETTINGS, Group

PRIVATE_FILE = 0o600
PRIVATE_DIR = 0o700
HEADER = "# Kalam settings. Written by kalam setup; run it again to change them. Keep this file private."
EXTRA_HEADER = "# Yours: kept as they are"


class UnwritableValueError(ValueError):
    pass


def read(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    return {name: value for name, value in dotenv_values(path, interpolate=False).items() if value}


def quoted(name: str, value: str) -> str:
    if any(character in value for character in "\n\r'\\"):
        raise UnwritableValueError(f"{name} contains a quote, a backslash or a line break")
    return f"'{value}'" if value else ""


def render(values: Mapping[str, str]) -> str:
    lines = [HEADER]
    for group in Group:
        present = [s for s in SETTINGS if s.group is group and values.get(s.name)]
        if present:
            lines += ["", f"# {group.value}"]
            lines += [f"{s.name}={quoted(s.name, values[s.name])}" for s in present]
    extra = {name: value for name, value in values.items() if name not in BY_NAME and value}
    if extra:
        lines += ["", EXTRA_HEADER]
        lines += [f"{name}={quoted(name, value)}" for name, value in extra.items()]
    return "\n".join(lines) + "\n"


def replace_file(path: Path, text: str, mode: int) -> None:
    path.parent.mkdir(mode=PRIVATE_DIR, parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=".kalam-", dir=path.parent)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        file.write(text)
    os.chmod(temporary, mode)
    os.replace(temporary, path)


def write(path: Path, values: Mapping[str, str]) -> None:
    replace_file(path, render(values), PRIVATE_FILE)
