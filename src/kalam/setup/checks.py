import json
import re
import socket
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import boto3
import botocore.exceptions
import psycopg
from alembic.config import Config
from alembic.script import ScriptDirectory

from kalam.adapters.embedder_factory import WORKERS_AI_EMBEDDERS
from kalam.adapters.embedders import EmbedModel
from kalam.adapters.workers_ai import API_BASE
from kalam.config import LOCAL_HOSTS

ACCOUNT_ID = re.compile(r"[0-9a-f]{32}")
POSTGRES_URL = re.compile(r"postgres(ql)?://", re.IGNORECASE)
MIN_POSTGRES = 14
TIMEOUT_SECONDS = 30
CONNECT_SECONDS = 10
PORT_WAIT_SECONDS = 0.5
MIN_PORT, MAX_PORT = 1024, 65535
R2_REGION = "auto"
DOCKER_HOST_NAME = "host.docker.internal"
WRONG_ACCOUNT_CODE = 7003
MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"


class CheckError(RuntimeError):
    pass


@dataclass(frozen=True)
class R2Access:
    endpoint: str
    bucket: str
    access_key: str
    secret_key: str
    prefix: str


def cloudflare(token: str, url: str, body: dict | None = None) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def error_codes(error: urllib.error.HTTPError) -> list[int]:
    try:
        return [entry["code"] for entry in json.load(error).get("errors", [])]
    except (ValueError, KeyError, TypeError):
        return []


def check_workers_ai(account_id: str, token: str, model: EmbedModel) -> str:
    embedder = WORKERS_AI_EMBEDDERS[model](
        None, post=lambda url, body: cloudflare(token, url, body), account_id=account_id
    )
    try:
        size = embedder.embed_queries(["kalam"]).shape[1]
    except urllib.error.HTTPError as error:
        if WRONG_ACCOUNT_CODE in error_codes(error):
            raise CheckError("Cloudflare does not know this account id") from error
        if error.code in (401, 403):
            raise CheckError(
                "Cloudflare refused the token: check that it is copied whole, belongs to this account "
                "and has Workers AI Read and Edit"
            ) from error
        raise CheckError(f"Workers AI answered with status {error.code}") from error
    except OSError as error:
        raise CheckError(f"could not reach Cloudflare: {error}") from error
    return f"{model.value} answered with {size} numbers"


def check_llm_listed(account_id: str, token: str, model: str) -> str:
    try:
        found = cloudflare(token, f"{API_BASE}/{account_id}/ai/models/search?per_page=200")["result"]
    except OSError as error:
        raise CheckError(f"could not list the models: {error}") from error
    if model not in {entry["name"] for entry in found}:
        raise CheckError(f"{model} is not offered by Workers AI any more; choose another with kalam setup")
    return model


def check_workflow(account_id: str, token: str, name: str) -> None:
    try:
        cloudflare(token, f"{API_BASE}/{account_id}/workflows/{name}")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise CheckError(
                f"there is no Workflow called {name} in this account; deploy it first"
            ) from error
        raise CheckError(f"Cloudflare refused the Workflows token (status {error.code})") from error
    except OSError as error:
        raise CheckError(f"could not reach Cloudflare: {error}") from error


def check_r2(access: R2Access) -> None:
    client = boto3.client(
        "s3",
        endpoint_url=access.endpoint,
        aws_access_key_id=access.access_key,
        aws_secret_access_key=access.secret_key,
        region_name=R2_REGION,
    )
    key = f"{access.prefix}/setup-check-{uuid.uuid4().hex}"
    try:
        client.put_object(Bucket=access.bucket, Key=key, Body=b"kalam")
        client.delete_object(Bucket=access.bucket, Key=key)
    except (botocore.exceptions.BotoCoreError, botocore.exceptions.ClientError, ValueError) as error:
        raise CheckError(f"could not write to the bucket: {error}") from error


def known_revisions() -> set[str]:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS).replace("%", "%%"))
    return {script.revision for script in ScriptDirectory.from_config(config).walk_revisions()}


def safe_reason(error: Exception, url: str) -> str:
    """Postgres quotes parts of a malformed address in its messages, and those can hold the password."""
    lines = str(error).strip().splitlines()
    login = url.partition("://")[2].rpartition("@")[0]
    secret_parts = [part for part in re.split(r"[@:/?#]", login.partition(":")[2]) if part]
    if not lines or not login or any(part in lines[-1] for part in secret_parts):
        return "the address is not valid; write special characters in the password as %40, %3A and so on"
    return lines[-1]


def check_database(url: str) -> str:
    try:
        with psycopg.connect(url, connect_timeout=CONNECT_SECONDS) as connection:
            version = connection.info.server_version // 10000
            vector = connection.execute(
                "select installed_version from pg_available_extensions where name = 'vector'"
            ).fetchone()
            ledger = connection.execute("select to_regclass('alembic_version')").fetchone()
            tracked = ledger is not None and ledger[0] is not None
            rows = connection.execute("select version_num from alembic_version").fetchall() if tracked else []
    except (psycopg.Error, ValueError) as error:
        raise CheckError(f"could not connect: {safe_reason(error, url)}") from None
    if version < MIN_POSTGRES:
        raise CheckError(f"this is Postgres {version}; Kalam needs {MIN_POSTGRES} or newer")
    if vector is None:
        raise CheckError("this server does not offer the pgvector extension, which Kalam needs")
    if any(row[0] not in known_revisions() for row in rows):
        raise CheckError("this database belongs to another application, or to a newer Kalam")
    state = "holds a Kalam library" if rows else "ready for a new library"
    return f"Postgres {version}, {state}"


def for_containers(url: str) -> str:
    parts = urlsplit(url)
    if parts.hostname not in LOCAL_HOSTS:
        return url
    login, separator, _ = parts.netloc.rpartition("@")
    port = f":{parts.port}" if parts.port else ""
    return urlunsplit(parts._replace(netloc=f"{login}{separator}{DOCKER_HOST_NAME}{port}"))


def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(PORT_WAIT_SECONDS)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            return False
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def http_status(url: str, password: str | None = None) -> int:
    headers = {"Authorization": f"Bearer {password}"} if password else {}
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers=headers), timeout=CONNECT_SECONDS
        ) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except OSError as error:
        raise CheckError(f"no answer at {url}") from error
