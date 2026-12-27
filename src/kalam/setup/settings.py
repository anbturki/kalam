from dataclasses import dataclass
from enum import StrEnum

from kalam import config
from kalam.adapters.embedders import EmbedModel
from kalam.domain.jobs import JobKind
from kalam.domain.settings import (
    BindAddress,
    DatabaseKind,
    Language,
    LlmModel,
    Protection,
    VideosAtOnce,
)

DATABASE_VAR = "KALAM_DATABASE"
DOCKER_DATABASE_URL_VAR = "KALAM_DOCKER_DATABASE_URL"
POSTGRES_PASSWORD_VAR = "KALAM_POSTGRES_PASSWORD"
UI_PORT_VAR = "KALAM_UI_PORT"
API_PORT_VAR = "KALAM_API_PORT"
POSTGRES_PORT_VAR = "KALAM_POSTGRES_PORT"
MCP_PORT_VAR = "KALAM_MCP_PORT"
VERSION_VAR = "KALAM_VERSION"
API_IMAGE_VAR = "KALAM_API_IMAGE"
UI_IMAGE_VAR = "KALAM_UI_IMAGE"
PROJECT_VAR = "COMPOSE_PROJECT_NAME"
PROFILES_VAR = "COMPOSE_PROFILES"
HOME_ID_VAR = "KALAM_HOME_ID"
DOCKER_POSTGRES_PROFILE = "local"
DEFAULT_PROJECT = "kalam"

WORKFLOW_VARS = {
    JobKind.EMBED: f"{config.WORKFLOW_PREFIX}{JobKind.EMBED.name}",
    JobKind.WORKFLOW: f"{config.WORKFLOW_PREFIX}{JobKind.WORKFLOW.name}",
    JobKind.TRANSCRIBE: f"{config.WORKFLOW_PREFIX}{JobKind.TRANSCRIBE.name}",
}
WORKFLOW_DEFAULT_NAMES = {
    JobKind.EMBED: "kalam-embed",
    JobKind.WORKFLOW: "kalam-run",
    JobKind.TRANSCRIBE: "kalam-transcribe",
}


class Need(StrEnum):
    REQUIRED = "yes"
    OPTIONAL = "no"
    AUTOMATIC = "set by setup"


class Group(StrEnum):
    CLOUDFLARE = "Cloudflare Workers AI"
    MODELS = "Models and language"
    DATABASE = "Database"
    PORTS = "Ports"
    ACCESS = "Who can reach it"
    FILES = "Files"
    WORKFLOWS = "Cloudflare Workflows and R2"
    DOCKER = "Docker"


@dataclass(frozen=True)
class Setting:
    name: str
    group: Group
    about: str
    need: Need = Need.OPTIONAL
    default: str = ""
    choices: type[StrEnum] | None = None
    secret: bool = False


SETTINGS = (
    Setting(
        config.ACCOUNT_ID_VAR,
        Group.CLOUDFLARE,
        "The Cloudflare account that runs the models",
        Need.REQUIRED,
    ),
    Setting(
        config.API_TOKEN_VAR,
        Group.CLOUDFLARE,
        "API token with Account, Workers AI, Read and Edit",
        Need.REQUIRED,
        secret=True,
    ),
    Setting(
        config.EMBED_MODEL_VAR,
        Group.MODELS,
        "Model that turns text into vectors; run kalam embed after a change",
        default=EmbedModel.BGE_M3.value,
        choices=EmbedModel,
    ),
    Setting(
        config.LLM_MODEL_VAR,
        Group.MODELS,
        "Language model for translation and workflows; another Workers AI text model id also works",
        default=LlmModel.GPT_OSS_120B.value,
        choices=LlmModel,
    ),
    Setting(
        config.LANGUAGE_VAR,
        Group.MODELS,
        "Spoken language chosen when you add a video or a file",
        default=Language.ARABIC.value,
        choices=Language,
    ),
    Setting(
        config.VIDEOS_AT_ONCE_VAR,
        Group.MODELS,
        "Videos fetched at the same time; higher numbers can trigger the YouTube bot check",
        default=VideosAtOnce.ONE.value,
        choices=VideosAtOnce,
    ),
    Setting(
        DATABASE_VAR,
        Group.DATABASE,
        "docker starts Postgres for you, external uses your own",
        default=DatabaseKind.DOCKER.value,
        choices=DatabaseKind,
    ),
    Setting(
        config.DATABASE_URL_VAR,
        Group.DATABASE,
        "Postgres address used by the command line, with the pgvector extension available",
        Need.REQUIRED,
        secret=True,
    ),
    Setting(
        DOCKER_DATABASE_URL_VAR,
        Group.DATABASE,
        "The same database as the containers reach it; empty means DATABASE_URL",
        Need.AUTOMATIC,
        secret=True,
    ),
    Setting(
        POSTGRES_PASSWORD_VAR,
        Group.DATABASE,
        "Password of the Postgres that setup starts",
        Need.AUTOMATIC,
        secret=True,
    ),
    Setting(UI_PORT_VAR, Group.PORTS, "Web app", default="3550"),
    Setting(API_PORT_VAR, Group.PORTS, "HTTP API, always on this computer only", default="3551"),
    Setting(
        POSTGRES_PORT_VAR,
        Group.PORTS,
        "Postgres that setup starts, always on this computer only",
        default="3552",
    ),
    Setting(MCP_PORT_VAR, Group.PORTS, "MCP server", default="3553"),
    Setting(
        config.BIND_VAR,
        Group.ACCESS,
        "Address the web app and MCP server listen on; 0.0.0.0 needs the password protection",
        default=BindAddress.THIS_COMPUTER.value,
        choices=BindAddress,
    ),
    Setting(
        config.PUBLIC_HOST_VAR,
        Group.ACCESS,
        "The one host name people open, for example kalam.example.com: the app at /, the MCP server at /mcp",
    ),
    Setting(
        config.ALLOWED_HOSTS_VAR,
        Group.ACCESS,
        "Any other names or addresses it answers to, separated by commas; localhost always works",
    ),
    Setting(
        config.PROTECTION_VAR,
        Group.ACCESS,
        "none for this computer only, password, or proxy when a sign-in service in front checks people",
        default=Protection.NONE.value,
        choices=Protection,
    ),
    Setting(
        config.ACCESS_PASSWORD_VAR,
        Group.ACCESS,
        f"Shared password of at least {config.MIN_PASSWORD_LENGTH} characters, when the protection is password",
        secret=True,
    ),
    Setting(
        config.CONTENT_DIR_VAR,
        Group.FILES,
        "Your glossary, spelling rules, translation prompts and workflow files",
        default="content in the settings folder",
    ),
    Setting(
        config.DATA_DIR_VAR,
        Group.FILES,
        "Working files of the command line; the containers use their own volume",
        default="data in the settings folder",
    ),
    Setting(
        config.MAX_UPLOAD_VAR,
        Group.FILES,
        "Largest upload in the web app, in megabytes, all files of one import together",
        default=str(config.DEFAULT_MAX_UPLOAD_MB),
    ),
    Setting(
        config.WORKFLOWS_TOKEN_VAR,
        Group.WORKFLOWS,
        "API token with Account, Workers Scripts, Edit; starts and stops Workflows",
        secret=True,
    ),
    Setting(WORKFLOW_VARS[JobKind.EMBED], Group.WORKFLOWS, "Workflow that embeds; empty runs it in the API"),
    Setting(
        WORKFLOW_VARS[JobKind.WORKFLOW],
        Group.WORKFLOWS,
        "Workflow that runs your workflows; empty runs them in the API",
    ),
    Setting(
        WORKFLOW_VARS[JobKind.TRANSCRIBE],
        Group.WORKFLOWS,
        "Workflow that transcribes recordings; needs R2; empty transcribes in the API",
    ),
    Setting(config.R2_ENDPOINT_VAR, Group.WORKFLOWS, "S3 address of the R2 account"),
    Setting(config.R2_BUCKET_VAR, Group.WORKFLOWS, "Bucket that holds audio while it is transcribed"),
    Setting(config.R2_ACCESS_KEY_VAR, Group.WORKFLOWS, "R2 access key id", secret=True),
    Setting(config.R2_SECRET_KEY_VAR, Group.WORKFLOWS, "R2 secret access key", secret=True),
    Setting(
        config.R2_PREFIX_VAR,
        Group.WORKFLOWS,
        "Folder inside the bucket",
        default=config.DEFAULT_R2_PREFIX,
    ),
    Setting(
        PROJECT_VAR,
        Group.DOCKER,
        "Name of this installation in Docker; two installations need two names",
        default=DEFAULT_PROJECT,
    ),
    Setting(
        PROFILES_VAR,
        Group.DOCKER,
        f"{DOCKER_POSTGRES_PROFILE} starts Postgres, empty does not",
        Need.AUTOMATIC,
    ),
    Setting(
        HOME_ID_VAR,
        Group.DOCKER,
        "Marks the Docker volumes of this installation, so another one never uses or deletes them",
        Need.AUTOMATIC,
    ),
    Setting(VERSION_VAR, Group.DOCKER, "Image version; follows the installed command", Need.AUTOMATIC),
    Setting(
        API_IMAGE_VAR,
        Group.DOCKER,
        "Image of the API, MCP server and migrations",
        default="ghcr.io/anbturki/kalam-api:VERSION",
    ),
    Setting(UI_IMAGE_VAR, Group.DOCKER, "Image of the web app", default="ghcr.io/anbturki/kalam-ui:VERSION"),
)
BY_NAME = {setting.name: setting for setting in SETTINGS}
