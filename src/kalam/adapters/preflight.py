import re
import shutil
import subprocess

from kalam.config import ConfigError
from kalam.domain.models import Check

MIN_DENO = (2, 3, 0)
VERSION_PATTERN = re.compile(r"(\d+)\.(\d+)\.(\d+)")


class PreflightError(ConfigError):
    pass


def tool_version(binary: str, flag: str) -> tuple[int, ...] | None:
    result = subprocess.run([binary, flag], check=False, capture_output=True, text=True)
    match = VERSION_PATTERN.search(result.stdout)
    return tuple(int(part) for part in match.groups()) if match else None


def check_binary(name: str, hint: str) -> Check:
    found = shutil.which(name)
    return Check(name, found is not None, found or hint)


def check_deno() -> Check:
    found = shutil.which("deno")
    if found is None:
        return Check(
            "deno",
            False,
            "not found: see https://docs.deno.com/runtime/getting_started/installation (YouTube needs a JS runtime)",
        )
    version = tool_version(found, "--version")
    if version is None or version < MIN_DENO:
        wanted = ".".join(map(str, MIN_DENO))
        return Check("deno", False, f"{found} is older than {wanted}: run deno upgrade")
    return Check("deno", True, ".".join(map(str, version)))


def run_checks() -> list[Check]:
    return [
        check_binary("yt-dlp", "not found: reinstall kalam, it comes with it"),
        check_deno(),
        check_binary("ffmpeg", "not found: install ffmpeg (brew install ffmpeg, apt install ffmpeg)"),
    ]


def require_ingest_tools() -> None:
    failed = [check for check in run_checks() if not check.ok]
    if failed:
        raise PreflightError("; ".join(f"{check.name} {check.detail}" for check in failed))
