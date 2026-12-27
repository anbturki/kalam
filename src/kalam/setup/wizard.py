from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import questionary
from questionary import Choice

from kalam import config
from kalam.adapters.embedders import EmbedModel
from kalam.domain.jobs import JobKind
from kalam.domain.settings import BindAddress, DatabaseKind, Language, LlmModel, Protection
from kalam.setup import checks, plan
from kalam.setup.settings import (
    API_PORT_VAR,
    DATABASE_VAR,
    MCP_PORT_VAR,
    POSTGRES_PASSWORD_VAR,
    POSTGRES_PORT_VAR,
    PROJECT_VAR,
    UI_PORT_VAR,
    WORKFLOW_DEFAULT_NAMES,
    WORKFLOW_VARS,
)
from kalam.setup.stack import Stack

Values = dict[str, str]
Problem = Callable[[str], str | None]

PORT_LABELS = {
    UI_PORT_VAR: "web app",
    API_PORT_VAR: "API",
    MCP_PORT_VAR: "MCP server",
    POSTGRES_PORT_VAR: "Postgres",
}
EMBED_LABELS = {
    EmbedModel.BGE_M3: "bge-m3: good with Arabic and English together",
    EmbedModel.QWEN3_0_6B: "qwen3-0.6b: the alternative",
}
LLM_LABELS = {
    LlmModel.GPT_OSS_120B: "gpt-oss-120b: the most natural Egyptian Arabic we found",
    LlmModel.GPT_OSS_20B: "gpt-oss-20b: smaller and cheaper",
    LlmModel.GEMMA_4_26B: "gemma-4-26b",
    LlmModel.QWEN_3_8_27B: "qwen3.8-27b",
    LlmModel.LLAMA_4_SCOUT: "llama-4-scout",
}
WORKFLOW_LABELS = {
    JobKind.EMBED: "embedding",
    JobKind.WORKFLOW: "your workflows",
    JobKind.TRANSCRIBE: "transcribing recordings (also needs an R2 bucket)",
}


class Reach(StrEnum):
    THIS_COMPUTER = "this-computer"
    BEHIND_PROXY = "behind-proxy"
    NETWORK = "network"


class Retry(StrEnum):
    AGAIN = "again"
    CANCEL = "cancel"


class PasswordSource(StrEnum):
    GENERATE = "generate"
    TYPE = "type"
    KEEP = "keep"


@dataclass(frozen=True)
class Options:
    home: Path
    verify: bool


def heading(text: str) -> None:
    questionary.print(f"\n{text}", style="bold")


def note(text: str) -> None:
    questionary.print(f"  {text}")


def good(text: str) -> None:
    questionary.print(f"  ok  {text}", style="fg:ansigreen")


def bad(text: str) -> None:
    questionary.print(f"  !!  {text}", style="fg:ansired")


def ask_text(label: str, default: str = "", problem: Problem | None = None, required: bool = True) -> str:
    def validate(value: str) -> bool | str:
        value = value.strip()
        if not value:
            return "needed" if required else True
        return (problem(value) if problem else None) or True

    return questionary.text(label, default=default, validate=validate).unsafe_ask().strip()


def ask_secret(label: str, saved: str, problem: Problem | None = None) -> str:
    def validate(value: str) -> bool | str:
        value = value.strip()
        if not value:
            return True if saved else "needed"
        return (problem(value) if problem else None) or True

    hint = " (Enter keeps the current one)" if saved else ""
    typed = questionary.password(f"{label}{hint}", validate=validate).unsafe_ask().strip()
    return typed or saved


def ask_choice(label: str, options: dict[str, str], default: str) -> str:
    choices = [Choice(title=title, value=value) for value, title in options.items()]
    return questionary.select(label, choices=choices, default=default).unsafe_ask()


def ask_yes(label: str, default: bool) -> bool:
    return questionary.confirm(label, default=default).unsafe_ask()


def try_again() -> None:
    chosen = ask_choice(
        "What now?", {Retry.AGAIN: "Enter it again", Retry.CANCEL: "Stop, change nothing"}, Retry.AGAIN
    )
    if chosen == Retry.CANCEL:
        raise KeyboardInterrupt


def until_it_works(ask: Callable[[], None], check: Callable[[], str], verify: bool) -> None:
    while True:
        ask()
        if not verify:
            return
        try:
            good(check())
            return
        except checks.CheckError as error:
            bad(str(error))
            try_again()


def cloudflare_step(values: Values, options: Options) -> None:
    heading("Cloudflare Workers AI")
    note("Runs every model: search vectors, speech to text and translation. Free daily allowance, then paid.")
    note("Account id: dash.cloudflare.com, Workers & Pages, Account details.")
    note("Token: dash.cloudflare.com/profile/api-tokens, Create Token, Custom token, with")
    note("  Account, Workers AI, Read  and  Account, Workers AI, Edit. Nothing else.")

    def ask() -> None:
        saved = values.get(config.ACCOUNT_ID_VAR, "")
        values[config.ACCOUNT_ID_VAR] = ask_text("Account id", saved, plan.account_problem)
        values[config.API_TOKEN_VAR] = ask_secret("API token", values.get(config.API_TOKEN_VAR, ""))

    def check() -> str:
        found = checks.check_workers_ai(
            values[config.ACCOUNT_ID_VAR], values[config.API_TOKEN_VAR], EmbedModel.BGE_M3
        )
        return f"Workers AI works: {found}"

    until_it_works(ask, check, options.verify)


def models_step(values: Values) -> None:
    heading("Models and language")
    before = values[config.EMBED_MODEL_VAR]
    values[config.EMBED_MODEL_VAR] = ask_choice(
        "Embedding model", {model.value: label for model, label in EMBED_LABELS.items()}, before
    )
    if values[config.EMBED_MODEL_VAR] != before:
        note("If the library already has videos, run kalam embed afterwards so search finds them.")
    saved = values[config.LLM_MODEL_VAR]
    models = {model.value: label for model, label in LLM_LABELS.items()}
    models.setdefault(saved, f"{saved}: the saved one")
    values[config.LLM_MODEL_VAR] = ask_choice("Language model for translation and workflows", models, saved)
    values[config.LANGUAGE_VAR] = ask_choice(
        "Language most of your recordings are in",
        {code.value: f"{code.name.capitalize()} ({code.value})" for code in Language},
        values[config.LANGUAGE_VAR],
    )


def database_step(values: Values, options: Options) -> None:
    heading("Where your library lives")
    note("Transcripts, vectors and plans are stored in Postgres.")
    values[DATABASE_VAR] = ask_choice(
        "Database",
        {
            DatabaseKind.DOCKER: "Start one for me in Docker, on this computer",
            DatabaseKind.EXTERNAL: "Use my own Postgres, for example Neon",
        },
        values[DATABASE_VAR],
    )
    if plan.uses_docker_database(values):
        return
    note("The address your provider shows, for example postgresql://user:password@host/db?sslmode=require")
    note("Postgres 14 or newer, with the pgvector extension available.")
    if plan.is_kalam_database(values):
        values.pop(config.DATABASE_URL_VAR)

    def ask() -> None:
        saved = values.get(config.DATABASE_URL_VAR, "")
        values[config.DATABASE_URL_VAR] = ask_secret("Postgres address", saved, plan.url_problem)

    until_it_works(ask, lambda: checks.check_database(values[config.DATABASE_URL_VAR]), options.verify)


def saved_reach(values: Values) -> Reach:
    if values[config.BIND_VAR] == BindAddress.ALL_NETWORKS:
        return Reach.NETWORK
    if values.get(config.PUBLIC_HOST_VAR):
        return Reach.BEHIND_PROXY
    return Reach.THIS_COMPUTER


def password_step(values: Values) -> None:
    saved = values.get(config.ACCESS_PASSWORD_VAR, "")
    options = {
        PasswordSource.GENERATE: "Generate a strong one",
        PasswordSource.TYPE: f"Type one (at least {config.MIN_PASSWORD_LENGTH} characters)",
    }
    if saved:
        options = {PasswordSource.KEEP: "Keep the saved one", **options}
    chosen = ask_choice("Password", options, next(iter(options)))
    if chosen == PasswordSource.TYPE:
        values[config.ACCESS_PASSWORD_VAR] = ask_secret("New password", "", plan.password_problem)
    if chosen == PasswordSource.GENERATE:
        values[config.ACCESS_PASSWORD_VAR] = plan.new_password()


def access_step(values: Values) -> None:
    heading("Who can reach it")
    note("Kalam has no user accounts. On this computer only, it asks for nothing.")
    reach = ask_choice(
        "Open it from",
        {
            Reach.THIS_COMPUTER: "This computer only",
            Reach.BEHIND_PROXY: "Other devices, through an HTTPS proxy or tunnel on this computer",
            Reach.NETWORK: "Other devices on my network, directly (no encryption)",
        },
        saved_reach(values),
    )
    if reach == Reach.THIS_COMPUTER:
        values[config.BIND_VAR] = BindAddress.THIS_COMPUTER.value
        values[config.PUBLIC_HOST_VAR] = values[config.ALLOWED_HOSTS_VAR] = ""
        values[config.PROTECTION_VAR] = Protection.NONE.value
        return
    note("Requests for any other name are refused.")
    if reach == Reach.NETWORK:
        values[config.ALLOWED_HOSTS_VAR] = ask_text(
            "Names or addresses of this computer, separated by commas (192.168.1.20, mymac.local)",
            values.get(config.ALLOWED_HOSTS_VAR, ""),
            plan.hosts_problem,
        )
        note("The password travels unencrypted on this network. Use this only on a network you trust.")
        values[config.PUBLIC_HOST_VAR] = ""
        values[config.BIND_VAR] = BindAddress.ALL_NETWORKS.value
        values[config.PROTECTION_VAR] = Protection.PASSWORD.value
        password_step(values)
        return
    if values[config.BIND_VAR] == BindAddress.ALL_NETWORKS:
        values[config.ALLOWED_HOSTS_VAR] = ""
    values[config.PUBLIC_HOST_VAR] = ask_text(
        "Host name people open (kalam.example.com)",
        values.get(config.PUBLIC_HOST_VAR, ""),
        plan.host_problem,
    )
    values[config.BIND_VAR] = BindAddress.THIS_COMPUTER.value
    saved = values[config.PROTECTION_VAR]
    values[config.PROTECTION_VAR] = ask_choice(
        "Protection",
        {
            Protection.PASSWORD: "One shared password, asked by the web app and the MCP server",
            Protection.PROXY: "My proxy already signs people in, for example Cloudflare Access",
        },
        Protection.PASSWORD if saved == Protection.NONE else saved,
    )
    if values[config.PROTECTION_VAR] == Protection.PASSWORD:
        password_step(values)
        return
    note("Kalam will trust everything your proxy lets through. Check that it signs people in on every path.")


def next_free(port: int, taken: set[int]) -> int:
    while port in taken or not checks.port_is_free(port):
        port += 1
    return port


def ports_step(values: Values, own: set[int]) -> None:
    heading("Ports")
    names = [name for name in PORT_LABELS if name != POSTGRES_PORT_VAR or plan.uses_docker_database(values)]
    proposed: dict[str, int] = {}
    for name in names:
        saved = int(values[name])
        taken = set(proposed.values())
        proposed[name] = saved if saved in own and saved not in taken else next_free(saved, taken)
    moved = [name for name in names if proposed[name] != int(values[name])]
    for name in moved:
        note(f"{values[name]} is in use, so the {PORT_LABELS[name]} gets {proposed[name]}.")
    summary = ", ".join(f"{PORT_LABELS[name]} {proposed[name]}" for name in names)
    if ask_yes(f"Use these ports: {summary}?", True):
        values.update({name: str(port) for name, port in proposed.items()})
        return
    used: set[int] = set()
    for name in names:

        def problem(value: str) -> str | None:
            found = plan.port_problem(value)
            if found:
                return found
            port = int(value)
            if port in used:
                return "another service already has this port"
            if port not in own and not checks.port_is_free(port):
                return "something on this computer already uses this port"
            return None

        values[name] = ask_text(f"Port of the {PORT_LABELS[name]}", str(proposed[name]), problem)
        used.add(int(values[name]))


def project_step(values: Values, options: Options) -> None:
    while True:
        stack = Stack(options.home, values)
        lost = (
            plan.uses_docker_database(values)
            and not values.get(POSTGRES_PASSWORD_VAR)
            and stack.has_database_volume()
        )
        others = stack.volume_of_another()
        if not lost and not others and not stack.is_taken_by_another():
            return
        heading("Name in Docker")
        if others:
            note(f"The Docker volume {others} belongs to another Kalam folder, or to something else.")
            note("Choose another name, so the two never share or delete each other's library.")
        elif lost:
            note(f"An earlier database called {stack.project} is still here, and its password is not saved.")
            note(f"Choose another name, or stop and remove it: docker volume rm {stack.project}_kalam-pgdata")
        else:
            note(f"Another Docker project is already called {stack.project}. This one needs its own name.")
        values[PROJECT_VAR] = ask_text("Name", f"{stack.project}-2", plan.project_problem)


def r2_step(values: Values, options: Options) -> None:
    note("Recordings wait in an R2 bucket while the Workflow reads them, then they are deleted.")
    note("Keys: dash.cloudflare.com, R2, Manage API tokens, Object Read & Write on that one bucket.")
    note("The check writes one tiny object and deletes it.")

    def ask() -> None:
        address = f"https://{values[config.ACCOUNT_ID_VAR]}.r2.cloudflarestorage.com"
        values[config.R2_ENDPOINT_VAR] = ask_text("R2 address", values.get(config.R2_ENDPOINT_VAR, address))
        values[config.R2_BUCKET_VAR] = ask_text("Bucket", values.get(config.R2_BUCKET_VAR, "kalam-media"))
        for name, label in (
            (config.R2_ACCESS_KEY_VAR, "Access key id"),
            (config.R2_SECRET_KEY_VAR, "Secret access key"),
        ):
            values[name] = ask_secret(label, values.get(name, ""))

    def check() -> str:
        prefix = values.get(config.R2_PREFIX_VAR, config.DEFAULT_R2_PREFIX)
        checks.check_r2(checks.R2Access(*(values[name] for name in plan.R2_VARS), prefix))
        return "the bucket accepts files"

    until_it_works(ask, check, options.verify)


def workflows_step(values: Values, options: Options) -> None:
    heading("Cloudflare Workflows (optional)")
    if plan.uses_docker_database(values):
        note("Skipped: Workflows run in Cloudflare and cannot reach a database on this computer.")
        note("Everything still works; long jobs run in the API and start again if it restarts.")
        for name in WORKFLOW_VARS.values():
            values[name] = ""
        return
    note("Long jobs can run in your Cloudflare account and survive a restart. You deploy a Worker first:")
    note("https://kalam.aliturki.com/docs/cloudflare-workflows")
    chosen = [kind for kind, name in WORKFLOW_VARS.items() if values.get(name)]
    if not ask_yes("Have you deployed it, and do you want to use it?", bool(chosen)):
        note("Skipped. Long jobs run in the API and start again if it restarts.")
        for name in WORKFLOW_VARS.values():
            values[name] = ""
        return
    kinds = questionary.checkbox(
        "Run in Workflows",
        choices=[
            Choice(title=label, value=kind, checked=kind in (chosen or [JobKind.EMBED, JobKind.WORKFLOW]))
            for kind, label in WORKFLOW_LABELS.items()
        ],
        validate=lambda picked: bool(picked) or "pick at least one with Space",
    ).unsafe_ask()
    note("Token: a second custom token with Account, Workers Scripts, Edit.")

    def ask() -> None:
        saved = values.get(config.WORKFLOWS_TOKEN_VAR, "")
        values[config.WORKFLOWS_TOKEN_VAR] = ask_secret("Workflows token", saved)
        for kind, name in WORKFLOW_VARS.items():
            if kind not in kinds:
                values[name] = ""
                continue
            default = values.get(name) or WORKFLOW_DEFAULT_NAMES[kind]
            values[name] = ask_text(f"Workflow for {WORKFLOW_LABELS[kind]}", default)

    def check() -> str:
        names = [values[WORKFLOW_VARS[kind]] for kind in kinds]
        for name in names:
            checks.check_workflow(values[config.ACCOUNT_ID_VAR], values[config.WORKFLOWS_TOKEN_VAR], name)
        return f"found {', '.join(names)}"

    until_it_works(ask, check, options.verify)
    if JobKind.TRANSCRIBE in kinds:
        r2_step(values, options)


def samples_step() -> bool:
    heading("Samples")
    note("A glossary, spelling rules, one workflow, and four short invented talks in Arabic and English,")
    note("so search has something to find. You can delete all of it later.")
    return ask_yes("Load the samples?", True)


def run(saved: Values, options: Options, first_time: bool, own_ports: set[int]) -> tuple[Values, bool]:
    values = plan.with_defaults(saved)
    questionary.print("kalam setup", style="bold")
    note(f"Settings go to {options.home / config.SETTINGS_NAME}, readable only by you.")
    note("Nothing is saved until the end. Ctrl+C stops and changes nothing.")
    cloudflare_step(values, options)
    models_step(values)
    database_step(values, options)
    access_step(values)
    ports_step(values, own_ports)
    project_step(values, options)
    workflows_step(values, options)
    samples = samples_step() if first_time else False
    return values, samples
