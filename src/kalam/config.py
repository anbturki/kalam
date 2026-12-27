import os
from enum import StrEnum
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

from kalam.adapters.embedders import EmbedModel
from kalam.domain.jobs import JobKind
from kalam.domain.settings import Language, LlmModel, Protection, VideosAtOnce

DATABASE_URL_VAR = "DATABASE_URL"
PSYCOPG_SCHEME = "postgresql+psycopg://"
PLAIN_SCHEMES = ("postgresql://", "postgres://")

HOME_VAR = "KALAM_HOME"
DEFAULT_HOME = Path.home() / ".kalam"
SETTINGS_NAME = ".env"
MARKER_NAME = ".kalam-home.json"
SOURCE_ROOT = Path(__file__).resolve().parents[2]
RESOURCES = Path(__file__).resolve().parent / "resources"


class ConfigError(RuntimeError):
    pass


def in_source_checkout() -> bool:
    return not os.environ.get(HOME_VAR) and (SOURCE_ROOT / "pyproject.toml").exists()


def chosen_home() -> Path:
    if in_source_checkout():
        return SOURCE_ROOT
    return Path(os.environ.get(HOME_VAR) or DEFAULT_HOME).expanduser().absolute()


def home_dir() -> Path:
    return chosen_home().resolve()


def settings_file() -> Path:
    return home_dir() / SETTINGS_NAME


def load_settings() -> None:
    file = settings_file()
    if file.exists() and not in_source_checkout() and not (file.parent / MARKER_NAME).is_file():
        raise ConfigError(f"{file} was not written by kalam setup: set {HOME_VAR} to a new or empty folder")
    load_dotenv(file, interpolate=False)


def plain_to_psycopg(url: str) -> str:
    for scheme in PLAIN_SCHEMES:
        if url.startswith(scheme):
            return PSYCOPG_SCHEME + url[len(scheme) :]
    return url


def database_url() -> str:
    url = required_env(DATABASE_URL_VAR)
    try:
        urlsplit(url).port  # noqa: B018
    except ValueError:
        raise ConfigError(f"{DATABASE_URL_VAR} is not a valid address") from None
    return plain_to_psycopg(url)


ACCOUNT_ID_VAR = "CLOUDFLARE_ACCOUNT_ID"
API_TOKEN_VAR = "CLOUDFLARE_API_TOKEN"
WORKFLOWS_TOKEN_VAR = "CLOUDFLARE_WORKFLOWS_TOKEN"
R2_ENDPOINT_VAR = "KALAM_R2_ENDPOINT"
R2_ACCESS_KEY_VAR = "KALAM_R2_ACCESS_KEY_ID"
R2_SECRET_KEY_VAR = "KALAM_R2_SECRET_ACCESS_KEY"
R2_BUCKET_VAR = "KALAM_R2_BUCKET"
R2_PREFIX_VAR = "KALAM_R2_PREFIX"
DEFAULT_R2_PREFIX = "kalam/audio"


def required_env(name: str) -> str:
    load_settings()
    value = os.environ.get(name)
    if not value:
        raise ConfigError(f"{name} is not set: run kalam setup, or set it in {settings_file()}")
    return value


def optional_env(name: str, default: str = "") -> str:
    load_settings()
    return os.environ.get(name, "").strip() or default


def choice_env[T: StrEnum](name: str, default: T) -> T:
    value = optional_env(name, default.value)
    choices = type(default)
    if value not in choices:
        allowed = ", ".join(member.value for member in choices)
        raise ConfigError(f"{name} is {value!r}; it must be one of: {allowed}")
    return choices(value)


LLM_MODEL_VAR = "KALAM_LLM_MODEL"
EMBED_MODEL_VAR = "KALAM_EMBED_MODEL"
LANGUAGE_VAR = "KALAM_LANGUAGE"
VIDEOS_AT_ONCE_VAR = "KALAM_VIDEOS_AT_ONCE"
CONTENT_DIR_VAR = "KALAM_CONTENT_DIR"
DATA_DIR_VAR = "KALAM_DATA_DIR"
MAX_UPLOAD_VAR = "KALAM_MAX_UPLOAD_MB"
DEFAULT_MAX_UPLOAD_MB = 2048


def llm_model() -> str:
    return optional_env(LLM_MODEL_VAR, LlmModel.GPT_OSS_120B.value)


def embed_model() -> EmbedModel:
    return choice_env(EMBED_MODEL_VAR, EmbedModel.BGE_M3)


def spoken_language() -> Language:
    return choice_env(LANGUAGE_VAR, Language.ARABIC)


def videos_at_once() -> int:
    return int(choice_env(VIDEOS_AT_ONCE_VAR, VideosAtOnce.ONE))


def content_dir() -> Path:
    return Path(optional_env(CONTENT_DIR_VAR, str(RESOURCES / "content"))).expanduser()


def max_upload_mb() -> int:
    value = optional_env(MAX_UPLOAD_VAR, str(DEFAULT_MAX_UPLOAD_MB))
    if not value.isdecimal() or int(value) < 1:
        raise ConfigError(f"{MAX_UPLOAD_VAR} is {value!r}; it must be a whole number of megabytes")
    return int(value)


def data_dir() -> Path:
    return Path(optional_env(DATA_DIR_VAR, str(home_dir() / "data"))).expanduser()


def r2_prefix() -> str:
    return optional_env(R2_PREFIX_VAR, DEFAULT_R2_PREFIX).strip("/")


WORKFLOW_PREFIX = "KALAM_WORKFLOW_"


def workflow_names() -> dict[JobKind, str]:
    names: dict[JobKind, str] = {}
    for kind in JobKind:
        name = os.environ.get(f"{WORKFLOW_PREFIX}{kind.name}", "").strip()
        if name:
            names[kind] = name
    return names


PUBLIC_HOST_VAR = "KALAM_PUBLIC_HOST"
ALLOWED_HOSTS_VAR = "KALAM_ALLOWED_HOSTS"
INTERNAL_HOSTS_VAR = "KALAM_INTERNAL_HOSTS"
BIND_VAR = "KALAM_BIND"
PROTECTION_VAR = "KALAM_PROTECTION"
ACCESS_PASSWORD_VAR = "KALAM_ACCESS_PASSWORD"
MIN_PASSWORD_LENGTH = 16
LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")


def host_list(name: str) -> tuple[str, ...]:
    return tuple(host.strip() for host in optional_env(name).split(",") if host.strip())


def other_hosts() -> tuple[str, ...]:
    return (*host_list(PUBLIC_HOST_VAR), *host_list(ALLOWED_HOSTS_VAR))


def allowed_hosts() -> tuple[str, ...]:
    return (*LOCAL_HOSTS, *host_list(INTERNAL_HOSTS_VAR), *other_hosts())


def protection() -> Protection:
    return choice_env(PROTECTION_VAR, Protection.NONE)


def is_local_only() -> bool:
    return protection() is Protection.NONE


def access_password() -> str | None:
    if protection() is not Protection.PASSWORD:
        return None
    password = required_env(ACCESS_PASSWORD_VAR)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ConfigError(f"{ACCESS_PASSWORD_VAR} must have at least {MIN_PASSWORD_LENGTH} characters")
    return password


def require_safe_exposure(listen_host: str) -> None:
    """Kalam has no accounts, so anything reachable from another computer must have protection in front of it."""
    address = optional_env(BIND_VAR, listen_host)
    chosen = protection()
    if address not in LOCAL_HOSTS and chosen is not Protection.PASSWORD:
        raise ConfigError(
            f"refusing to listen on {address} without a password: set {PROTECTION_VAR}={Protection.PASSWORD.value} "
            f"and {ACCESS_PASSWORD_VAR}, or run kalam setup"
        )
    if other_hosts() and chosen is Protection.NONE:
        raise ConfigError(
            f"{PUBLIC_HOST_VAR} or {ALLOWED_HOSTS_VAR} is set but {PROTECTION_VAR} is {Protection.NONE.value}: "
            f"choose {Protection.PASSWORD.value} or {Protection.PROXY.value}, or run kalam setup"
        )
