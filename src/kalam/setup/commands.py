import argparse
import os
import shutil
import stat
import sys
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

import questionary

from kalam import config
from kalam.adapters.embedders import EmbedModel
from kalam.adapters.preflight import run_checks
from kalam.application.events import EventKind
from kalam.domain.jobs import JobKind
from kalam.domain.models import Check
from kalam.domain.settings import BindAddress, DatabaseKind, Protection
from kalam.output import Output
from kalam.setup import checks, content, envfile, plan, wizard
from kalam.setup.settings import (
    API_PORT_VAR,
    BY_NAME,
    DATABASE_VAR,
    HOME_ID_VAR,
    MCP_PORT_VAR,
    PROJECT_VAR,
    SETTINGS,
    UI_PORT_VAR,
    WORKFLOW_VARS,
    Group,
    Need,
    Setting,
)
from kalam.setup.home import check_home, claim_home, own_paths, remove_home, require_home
from kalam.setup.stack import DockerError, Stack, package_version, require_docker

INSTALL_SOURCE = "git+https://github.com/anbturki/kalam"
PASSWORD_PLACEHOLDER = "<password>"
UNAUTHORIZED = 401


class SetupError(config.ConfigError):
    pass


class SettingsFormat(StrEnum):
    TABLE = "table"
    MARKDOWN = "markdown"
    ENV = "env"


COMMANDS = ("setup", "start", "stop", "doctor", "settings", "uninstall")


def add_parsers(commands: "argparse._SubParsersAction[argparse.ArgumentParser]") -> None:
    setup = commands.add_parser("setup", help="ask for your settings, check them, and start Kalam")
    setup.add_argument("--yes", action="store_true", help="ask nothing: take settings from the environment")
    setup.add_argument(
        "--samples", action="store_true", help="with --yes, load the sample glossary and talks"
    )
    setup.add_argument("--no-start", action="store_true", help="save the settings without starting anything")
    setup.add_argument("--no-verify", action="store_true", help="do not contact Cloudflare or the database")
    commands.add_parser("start", help="start Kalam, or update it to the installed version")
    commands.add_parser("stop", help="stop Kalam and keep everything")
    commands.add_parser("doctor", help="check the settings, the services and the tools")
    listed = commands.add_parser("settings", help="list every setting")
    listed.add_argument(
        "--format", type=SettingsFormat, choices=list(SettingsFormat), default=SettingsFormat.TABLE
    )
    removal = commands.add_parser("uninstall", help="remove the containers")
    removal.add_argument("--delete-data", action="store_true", help="also delete the library and settings")
    removal.add_argument("--yes", action="store_true", help="do not ask")


def saved_settings(home: Path) -> dict[str, str]:
    marker = require_home(home)
    values = envfile.read(home / config.SETTINGS_NAME)
    if not values:
        raise SetupError(f"no settings in {home}: run kalam setup")
    return {**values, HOME_ID_VAR: marker.id}


def from_environment() -> dict[str, str]:
    """Many projects export DATABASE_URL, so it counts only next to the choice to use your own Postgres."""
    found = {name: os.environ[name].strip() for name in BY_NAME if os.environ.get(name, "").strip()}
    found.pop(HOME_ID_VAR, None)
    if found.get(DATABASE_VAR) != DatabaseKind.EXTERNAL and found.pop(config.DATABASE_URL_VAR, None):
        wizard.note(f"Ignored {config.DATABASE_URL_VAR} from your environment.")
        wizard.note(f"To use that database, set {DATABASE_VAR}={DatabaseKind.EXTERNAL.value} too.")
    return found


def verify_all(values: dict[str, str]) -> None:
    account, token = values[config.ACCOUNT_ID_VAR], values[config.API_TOKEN_VAR]
    wizard.good(checks.check_workers_ai(account, token, EmbedModel(values[config.EMBED_MODEL_VAR])))
    if not plan.uses_docker_database(values):
        wizard.good(checks.check_database(values[config.DATABASE_URL_VAR]))
    names = [values[name] for name in WORKFLOW_VARS.values() if values.get(name)]
    for name in names:
        checks.check_workflow(account, values[config.WORKFLOWS_TOKEN_VAR], name)
        wizard.good(f"found the Workflow {name}")
    if values.get(WORKFLOW_VARS[JobKind.TRANSCRIBE]):
        prefix = values.get(config.R2_PREFIX_VAR, config.DEFAULT_R2_PREFIX)
        checks.check_r2(checks.R2Access(*(values[name] for name in plan.R2_VARS), prefix))
        wizard.good("the bucket accepts files")


def require_own_name(stack: Stack) -> None:
    if stack.is_taken_by_another():
        raise SetupError(
            f"another Docker project is already called {stack.project}: set {PROJECT_VAR} to another name"
        )
    volume = stack.volume_of_another()
    if volume:
        raise SetupError(
            f"the Docker volume {volume} was not made from this folder: set {PROJECT_VAR} to another name"
        )


def without_questions(home: Path, saved: dict[str, str], verify: bool, start: bool) -> dict[str, str]:
    values = plan.complete({**saved, **from_environment()}, home)
    found = plan.problems(values)
    if found:
        raise SetupError("settings are not complete:\n  " + "\n  ".join(found))
    if verify:
        verify_all(values)
    if start:
        stack = Stack(home, values)
        require_own_name(stack)
        own = stack.published_ports()
        busy = [
            name
            for name in plan.PORT_VARS
            if int(values[name]) not in own and not checks.port_is_free(int(values[name]))
            if name != plan.POSTGRES_PORT_VAR or plan.uses_docker_database(values)
        ]
        if busy:
            raise SetupError("ports in use: " + ", ".join(f"{name}={values[name]}" for name in busy))
    return values


def with_questions(
    home: Path, saved: dict[str, str], verify: bool, start: bool, first_time: bool
) -> tuple[dict[str, str], bool]:
    if not sys.stdin.isatty():
        raise SetupError("kalam setup asks questions in a terminal; for scripts use kalam setup --yes")
    own = Stack(home, saved).published_ports() if saved else set()
    options = wizard.Options(home=home, verify=verify)
    answers, samples = wizard.run(saved, options, first_time, own)
    values = plan.complete(answers, home)
    found = plan.problems(values)
    if found:
        raise SetupError("\n  ".join(["these settings do not work together:", *found]))
    wizard.heading("Ready")
    question = "Save the settings and start Kalam?" if start else "Save the settings?"
    if not wizard.ask_yes(question, True):
        raise KeyboardInterrupt
    return values, samples


def run_setup(args: argparse.Namespace, out: Output) -> int:
    home = config.home_dir()
    marker = check_home(home)
    saved = envfile.read(home / config.SETTINGS_NAME)
    first_time = not saved
    if marker:
        saved[HOME_ID_VAR] = marker.id
    verify, start, samples = not args.no_verify, not args.no_start, args.samples
    if start:
        require_docker()
    try:
        if args.yes:
            values = without_questions(home, saved, verify, start)
        else:
            values, samples = with_questions(home, saved, verify, start, first_time)
    except KeyboardInterrupt:
        questionary.print("\nStopped. Nothing was saved or changed.")
        return 1
    values[HOME_ID_VAR] = claim_home(home).id
    envfile.write(home / config.SETTINGS_NAME, values)
    stack = Stack(home, values)
    stack.install_file()
    content.install_content(Path(values[config.CONTENT_DIR_VAR]).expanduser(), samples)
    wizard.good(f"saved {home / config.SETTINGS_NAME}")
    if not start:
        out.text(f"\nStart it with: {command_hint('start')}\n")
        return 0
    stack.up()
    if samples:
        load_samples(out)
    out.text(summary(values, home))
    return 0


def load_samples(out: Output) -> None:
    from kalam.adapters.embedder_factory import make_embedder
    from kalam.adapters.postgres.index import PostgresChunkIndex
    from kalam.adapters.postgres.transcripts import PostgresTranscriptStore
    from kalam.adapters.postgres.vectors import PostgresVectorStore
    from kalam.adapters.whisper_workers_ai import WorkersAiWhisper
    from kalam.application.own_files import import_files
    from kalam.application.workflows import embed_chunks, index_videos

    os.environ.update(envfile.read(config.settings_file()))
    url = config.database_url()
    store = PostgresTranscriptStore(url)
    for talk in content.sample_talks():
        import_files([talk.path], talk.language, talk.title, store, WorkersAiWhisper(), out.emit)
    index_videos(store, PostgresChunkIndex(url), out.emit)
    embed_chunks(PostgresVectorStore(url), make_embedder(None, None), out.emit)


def is_installed() -> bool:
    """uvx runs from a temporary environment that is on PATH now, and gone in the next terminal."""
    own = Path(sys.prefix).resolve()
    folders = [
        f for f in os.environ.get("PATH", "").split(os.pathsep) if f and Path(f).resolve().parent != own
    ]
    return shutil.which("kalam", path=os.pathsep.join(folders)) is not None


def command_hint(command: str) -> str:
    if config.in_source_checkout():
        return f"uv run kalam {command}"
    prefix = f"{config.HOME_VAR}={config.home_dir()} " if os.environ.get(config.HOME_VAR) else ""
    if is_installed():
        return f"{prefix}kalam {command}"
    return f"{prefix}uvx --from {INSTALL_SOURCE} kalam {command}"


def summary(values: dict[str, str], home: Path) -> str:
    mcp = f"claude mcp add --transport http kalam http://127.0.0.1:{values[MCP_PORT_VAR]}/mcp"
    lines = ["", "Kalam is running.", "", f"  Web app     http://localhost:{values[UI_PORT_VAR]}"]
    if values.get(config.PUBLIC_HOST_VAR):
        lines.append(
            f"  Proxy       send https://{values[config.PUBLIC_HOST_VAR]} to port {values[UI_PORT_VAR]}; it serves /mcp too"
        )
    if values[config.PROTECTION_VAR] == Protection.PASSWORD:
        lines.append(
            f"  Password    {config.ACCESS_PASSWORD_VAR} in {home / config.SETTINGS_NAME}, any user name"
        )
        mcp += f' --header "Authorization: Bearer {PASSWORD_PLACEHOLDER}"'
    lines += [
        f"  MCP server  {mcp}",
        f"  API         http://127.0.0.1:{values[API_PORT_VAR]}/docs",
        "",
        f"  Check it    {command_hint('doctor')}",
        f"  Add a video {command_hint('sync URL')}",
        f"  Stop it     {command_hint('stop')}",
        "",
    ]
    return "\n".join(lines)


def run_start(out: Output) -> int:
    home = config.home_dir()
    values = plan.complete(saved_settings(home), home)
    found = plan.problems(values)
    if found:
        raise SetupError("settings need attention, run kalam setup:\n  " + "\n  ".join(found))
    require_docker()
    stack = Stack(home, values)
    require_own_name(stack)
    claim_home(home)
    envfile.write(home / config.SETTINGS_NAME, values)
    stack.install_file()
    content.install_content(Path(values[config.CONTENT_DIR_VAR]).expanduser(), with_samples=False)
    stack.up()
    out.text(summary(values, home))
    return 0


def run_stop(out: Output) -> int:
    home = config.home_dir()
    values = saved_settings(home)
    require_docker()
    stack = Stack(home, values)
    require_own_name(stack)
    stack.down()
    out.text(f"Stopped. Your library and settings are kept. Start again with: {command_hint('start')}\n")
    return 0


def deletion_list(volumes: list[str], paths: list[Path]) -> str:
    lines = ["This deletes the containers and:", *(f"  Docker volume {name}" for name in volumes)]
    lines += [f"  {path}{' and everything in it' if path.is_dir() else ''}" for path in paths]
    return "\n".join(lines) + "\n"


def run_uninstall(args: argparse.Namespace, out: Output) -> int:
    home = config.home_dir()
    values = saved_settings(home)
    require_docker()
    stack = Stack(home, values)
    require_own_name(stack)
    if not args.delete_data:
        stack.down()
        out.text(f"Containers removed. Kept: the library, and {home}\nDelete those too: --delete-data\n")
        return 0
    volumes = stack.own_volumes()
    out.text(deletion_list(volumes, own_paths(home)))
    if not args.yes:
        typed = questionary.text(f"This cannot be undone. Type {stack.project} to go on").ask()
        if typed != stack.project:
            out.text("Nothing was deleted.\n")
            return 1
    stack.down()
    stack.delete_volumes(volumes)
    remove_home(home)
    out.text("Deleted.\n")
    if home.exists() and not config.in_source_checkout():
        out.text(f"Kept: {home} has files that Kalam did not make.\n")
    if not plan.uses_docker_database(plan.with_defaults(values)):
        out.text("Your own Postgres was not touched: drop Kalam's tables there if you want them gone.\n")
    return 0


def attempt(name: str, check: Callable[[], str]) -> Check:
    try:
        return Check(name, True, check())
    except (checks.CheckError, DockerError, config.ConfigError) as error:
        return Check(name, False, str(error))


def check_file(path: Path) -> str:
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        raise SetupError(f"others on this computer can read {path}: run chmod 600 {path}")
    return str(path)


def check_values(values: dict[str, str]) -> str:
    found = plan.problems(values)
    if found:
        raise SetupError("; ".join(found))
    return "complete"


def check_protection(values: dict[str, str]) -> str:
    chosen = values[config.PROTECTION_VAR]
    if chosen == Protection.PROXY:
        return "your proxy signs people in; Kalam itself asks for nothing"
    if chosen == Protection.NONE:
        return "none, this computer only"
    for port, path in (
        (values[UI_PORT_VAR], "/"),
        (values[API_PORT_VAR], "/stats"),
        (values[MCP_PORT_VAR], "/mcp"),
    ):
        url = f"http://127.0.0.1:{port}{path}"
        if checks.http_status(url) != UNAUTHORIZED:
            raise SetupError(f"{url} answers without the password")
        if checks.http_status(url, values[config.ACCESS_PASSWORD_VAR]) == UNAUTHORIZED:
            raise SetupError(f"{url} refuses the saved password")
    if values[config.BIND_VAR] == BindAddress.ALL_NETWORKS:
        return "password asked everywhere; no encryption on this network"
    return "password asked everywhere"


def check_service(url: str) -> str:
    status = checks.http_status(url)
    if status >= 500:
        raise checks.CheckError(f"{url} answered with status {status}")
    return url


def run_doctor(out: Output) -> int:
    home = config.home_dir()
    values = plan.with_defaults(saved_settings(home))
    account, token = values.get(config.ACCOUNT_ID_VAR, ""), values.get(config.API_TOKEN_VAR, "")
    model = EmbedModel(values[config.EMBED_MODEL_VAR])

    def docker_ready() -> str:
        require_docker()
        return f"Kalam {package_version()}"

    needed = [
        attempt("settings file", lambda: check_file(home / config.SETTINGS_NAME)),
        attempt("settings", lambda: check_values(values)),
        attempt("workers ai", lambda: checks.check_workers_ai(account, token, model)),
        attempt(
            "language model", lambda: checks.check_llm_listed(account, token, values[config.LLM_MODEL_VAR])
        ),
        attempt("docker", docker_ready),
        attempt("database", lambda: checks.check_database(values.get(config.DATABASE_URL_VAR, ""))),
        attempt("web app", lambda: check_service(f"http://127.0.0.1:{values[UI_PORT_VAR]}/")),
        attempt("api", lambda: check_service(f"http://127.0.0.1:{values[API_PORT_VAR]}/health")),
        attempt("mcp server", lambda: check_service(f"http://127.0.0.1:{values[MCP_PORT_VAR]}/mcp")),
        attempt("protection", lambda: check_protection(values)),
    ]
    for check in needed:
        out.emit(EventKind.CHECK, {"name": check.name, "ok": check.ok, "detail": check.detail})
    tools = run_checks()
    for check in tools:
        out.emit(
            EventKind.CHECK,
            {"name": check.name, "ok": check.ok, "detail": check.detail, "optional": True},
        )
    if not all(tool.ok for tool in tools):
        out.text("Optional tools are only needed to add videos or recordings from the command line.\n")
    return 0 if all(check.ok for check in needed) else 1


def needed_text(setting: Setting) -> str:
    return {Need.REQUIRED: "yes", Need.OPTIONAL: "no", Need.AUTOMATIC: "set for you"}[setting.need]


def settings_table() -> str:
    lines = [f"{s.name:30} {needed_text(s):12} {s.default or '-':32} {s.about}" for s in SETTINGS]
    return "\n".join([f"{'Setting':30} {'Required':12} {'Default':32} What it does", *lines]) + "\n"


def settings_markdown() -> str:
    lines: list[str] = []
    for group in Group:
        lines += [
            f"## {group.value}",
            "",
            "| Setting | Required | Default | What it does |",
            "| --- | --- | --- | --- |",
        ]
        for setting in (s for s in SETTINGS if s.group is group):
            default = f"`{setting.default}`" if setting.default else "empty"
            about = setting.about
            if setting.choices:
                about += ". One of " + ", ".join(f"`{member.value}`" for member in setting.choices)
            lines.append(f"| `{setting.name}` | {needed_text(setting)} | {default} | {about}. |")
        lines.append("")
    return "\n".join(lines)


def settings_env() -> str:
    lines = [
        "# Every Kalam setting. uv run kalam setup writes this file for you as .env;",
        "# to do it by hand, copy it to .env and fill in what is required.",
    ]
    for group in Group:
        lines += ["", f"# {group.value}"]
        for setting in (s for s in SETTINGS if s.group is group):
            choices = (
                f" ({' | '.join(member.value for member in setting.choices)})" if setting.choices else ""
            )
            lines.append(f"# {setting.about}{choices}")
            required = setting.need is Need.REQUIRED
            value = setting.default if setting.default and " " not in setting.default else ""
            lines.append(f"{setting.name}=" if required else f"# {setting.name}={value}")
    return "\n".join(lines) + "\n"


def run_settings(args: argparse.Namespace, out: Output) -> int:
    render = {
        SettingsFormat.TABLE: settings_table,
        SettingsFormat.MARKDOWN: settings_markdown,
        SettingsFormat.ENV: settings_env,
    }
    out.text(render[args.format]())
    return 0


def run(args: argparse.Namespace, out: Output) -> int:
    handlers = {
        "setup": lambda: run_setup(args, out),
        "start": lambda: run_start(out),
        "stop": lambda: run_stop(out),
        "doctor": lambda: run_doctor(out),
        "settings": lambda: run_settings(args, out),
        "uninstall": lambda: run_uninstall(args, out),
    }
    return handlers[args.command]()
