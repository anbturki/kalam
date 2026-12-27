import re
import secrets
from collections.abc import Mapping
from pathlib import Path

from kalam import config
from kalam.domain.jobs import JobKind
from kalam.domain.settings import BindAddress, DatabaseKind, Protection
from kalam.setup.checks import ACCOUNT_ID, MAX_PORT, MIN_PORT, POSTGRES_URL, for_containers
from kalam.setup.settings import (
    API_PORT_VAR,
    BY_NAME,
    DATABASE_VAR,
    DEFAULT_PROJECT,
    DOCKER_DATABASE_URL_VAR,
    DOCKER_POSTGRES_PROFILE,
    MCP_PORT_VAR,
    POSTGRES_PASSWORD_VAR,
    POSTGRES_PORT_VAR,
    PROFILES_VAR,
    PROJECT_VAR,
    SETTINGS,
    UI_PORT_VAR,
    VERSION_VAR,
    WORKFLOW_VARS,
)
from kalam.setup.stack import package_version

PORT_VARS = (UI_PORT_VAR, API_PORT_VAR, POSTGRES_PORT_VAR, MCP_PORT_VAR)
SETTINGS_WITH_DEFAULTS = tuple(s for s in SETTINGS if s.default and (s.choices or s.name in PORT_VARS))
HOST_VARS = (config.PUBLIC_HOST_VAR, config.ALLOWED_HOSTS_VAR)
R2_VARS = (config.R2_ENDPOINT_VAR, config.R2_BUCKET_VAR, config.R2_ACCESS_KEY_VAR, config.R2_SECRET_KEY_VAR)
PASSWORD_BYTES = 24
HOST_NAME = re.compile(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?", re.IGNORECASE)
PROJECT_NAME = re.compile(r"[a-z0-9][a-z0-9_-]*")
POSTGRES_USER = "kalam"


def new_password() -> str:
    return secrets.token_urlsafe(PASSWORD_BYTES)


def with_defaults(values: Mapping[str, str]) -> dict[str, str]:
    filled = {name: value for name, value in values.items() if value}
    if filled.get(config.DATABASE_URL_VAR) and not filled.get(DATABASE_VAR):
        filled[DATABASE_VAR] = DatabaseKind.EXTERNAL.value
    for setting in SETTINGS_WITH_DEFAULTS:
        filled.setdefault(setting.name, setting.default)
    filled.setdefault(PROJECT_VAR, DEFAULT_PROJECT)
    filled[VERSION_VAR] = package_version()
    return filled


def uses_docker_database(values: Mapping[str, str]) -> bool:
    return values[DATABASE_VAR] == DatabaseKind.DOCKER


def is_kalam_database(values: Mapping[str, str]) -> bool:
    login = f"//{POSTGRES_USER}:{values.get(POSTGRES_PASSWORD_VAR, '')}@"
    return bool(values.get(POSTGRES_PASSWORD_VAR)) and login in values.get(config.DATABASE_URL_VAR, "")


def with_database(values: Mapping[str, str]) -> dict[str, str]:
    filled = dict(values)
    if not uses_docker_database(filled):
        filled[DOCKER_DATABASE_URL_VAR] = for_containers(filled.get(config.DATABASE_URL_VAR, ""))
        filled[PROFILES_VAR] = ""
        return filled
    password = filled.setdefault(POSTGRES_PASSWORD_VAR, new_password())
    login = f"postgresql://{POSTGRES_USER}:{password}"
    filled[config.DATABASE_URL_VAR] = f"{login}@127.0.0.1:{filled[POSTGRES_PORT_VAR]}/{POSTGRES_USER}"
    filled[DOCKER_DATABASE_URL_VAR] = f"{login}@postgres:5432/{POSTGRES_USER}"
    filled[PROFILES_VAR] = DOCKER_POSTGRES_PROFILE
    return filled


def with_protection(values: Mapping[str, str]) -> dict[str, str]:
    filled = dict(values)
    if filled[config.PROTECTION_VAR] == Protection.PASSWORD:
        filled.setdefault(config.ACCESS_PASSWORD_VAR, new_password())
    return filled


def complete(values: Mapping[str, str], home: Path) -> dict[str, str]:
    filled = with_protection(with_database(with_defaults(values)))
    filled.setdefault(config.CONTENT_DIR_VAR, str(home / "content"))
    return filled


def account_problem(value: str) -> str | None:
    if not ACCOUNT_ID.fullmatch(value):
        return "an account id has 32 letters a to f and digits"
    return None


def port_problem(value: str) -> str | None:
    if not value.isdigit() or not MIN_PORT <= int(value) <= MAX_PORT:
        return f"a port is a number from {MIN_PORT} to {MAX_PORT}"
    return None


def upload_problem(value: str) -> str | None:
    return None if value.isdecimal() and int(value) > 0 else "a whole number of megabytes, 1 or more"


def host_problem(value: str) -> str | None:
    return (
        None
        if HOST_NAME.fullmatch(value)
        else "only the name, like kalam.example.com: no https:// and no port"
    )


def hosts_problem(value: str) -> str | None:
    wrong = [host for host in value.split(",") if host.strip() and not HOST_NAME.fullmatch(host.strip())]
    return f"not a host name: {wrong[0].strip()} (no https:// and no port)" if wrong else None


def password_problem(value: str) -> str | None:
    if len(value) < config.MIN_PASSWORD_LENGTH:
        return f"use at least {config.MIN_PASSWORD_LENGTH} characters"
    if not value.isascii() or not value.isprintable() or any(c in value for c in " '\\"):
        return "use letters, digits and symbols, without spaces, quotes or backslashes"
    return None


def project_problem(value: str) -> str | None:
    if not PROJECT_NAME.fullmatch(value):
        return "use small letters, digits, - and _"
    return None


def url_problem(value: str) -> str | None:
    if not POSTGRES_URL.match(value):
        return "it starts with postgresql://"
    return None


def choice_problems(values: Mapping[str, str]) -> list[str]:
    found = []
    for name, value in values.items():
        setting = BY_NAME.get(name)
        if setting is None or setting.choices is None or name == config.LLM_MODEL_VAR:
            continue
        allowed = [member.value for member in setting.choices]
        if value not in allowed:
            found.append(f"{name}: choose one of {', '.join(allowed)}")
    return found


def exposure_problems(values: Mapping[str, str]) -> list[str]:
    chosen = values[config.PROTECTION_VAR]
    found = []
    if values[config.BIND_VAR] == BindAddress.ALL_NETWORKS and chosen != Protection.PASSWORD:
        found.append(f"{config.BIND_VAR}: listening on every network needs {config.PROTECTION_VAR}=password")
    if any(values.get(name) for name in HOST_VARS) and chosen == Protection.NONE:
        found.append(
            f"{config.PUBLIC_HOST_VAR}, {config.ALLOWED_HOSTS_VAR}: other host names need {config.PROTECTION_VAR}=password or proxy"
        )
    return found


def workflow_problems(values: Mapping[str, str]) -> list[str]:
    chosen = [kind for kind, name in WORKFLOW_VARS.items() if values.get(name)]
    found = []
    if chosen and uses_docker_database(values):
        found.append("Cloudflare Workflows cannot reach a database on this computer; use an external one")
    if chosen and not values.get(config.WORKFLOWS_TOKEN_VAR):
        found.append(f"{config.WORKFLOWS_TOKEN_VAR}: needed to start Workflows")
    if JobKind.TRANSCRIBE in chosen:
        found += [f"{name}: needed to transcribe in a Workflow" for name in R2_VARS if not values.get(name)]
    return found


def problems(values: Mapping[str, str]) -> list[str]:
    """Everything wrong with a complete set of values that can be known without asking a service."""
    found = choice_problems(values)
    if found:
        return found
    checked = {
        config.ACCOUNT_ID_VAR: account_problem,
        config.DATABASE_URL_VAR: url_problem,
        config.PUBLIC_HOST_VAR: host_problem,
        config.ALLOWED_HOSTS_VAR: hosts_problem,
        PROJECT_VAR: project_problem,
        config.MAX_UPLOAD_VAR: upload_problem,
        **{name: port_problem for name in PORT_VARS},
    }
    if values[config.PROTECTION_VAR] == Protection.PASSWORD:
        checked[config.ACCESS_PASSWORD_VAR] = password_problem
    for name, problem in checked.items():
        value = values.get(name, "")
        if not value and name in (*HOST_VARS, config.MAX_UPLOAD_VAR):
            continue
        reason = problem(value) if value else "missing"
        if reason:
            found.append(f"{name}: {reason}")
    if not values.get(config.API_TOKEN_VAR):
        found.append(f"{config.API_TOKEN_VAR}: missing")
    if len({values[name] for name in PORT_VARS}) != len(PORT_VARS):
        found.append("two services have the same port")
    return found + exposure_problems(values) + workflow_problems(values)
