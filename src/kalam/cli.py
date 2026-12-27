import argparse
import json
import os
import sys
import sysconfig
from pathlib import Path

from sqlalchemy.exc import OperationalError

from kalam.adapters.embedder_factory import make_embedder
from kalam.adapters.embedders import EmbedModel
from kalam.adapters.engine import make_engine
from kalam.adapters.json_store import JsonTranscriptStore
from kalam.adapters.mcp_server import build_server, mcp_http_app
from kalam.adapters.postgres.index import PostgresChunkIndex
from kalam.adapters.postgres.channel_tags import PostgresChannelTags
from kalam.adapters.postgres.lexicon import PostgresLexicon
from kalam.adapters.postgres.pace import PostgresPaceSource
from kalam.adapters.postgres.plan import PostgresPlanStore
from kalam.adapters.postgres.speakers import PostgresSpeakerStore
from kalam.adapters.postgres.term_sheet import PostgresTermSheet
from kalam.adapters.postgres.transcripts import PostgresTranscriptStore
from kalam.adapters.postgres.vectors import PostgresVectorStore
from kalam.adapters.postgres.workflows import PostgresWorkflowStore
from kalam.adapters.preflight import require_ingest_tools
from kalam.adapters.whisper_workers_ai import WorkersAiWhisper
from kalam.adapters.ytdlp import YtDlpMedia
from kalam.application.events import EventKind
from kalam.application.export import ExportFormat, export
from kalam.application.ingest import Ingest
from kalam.application.own_files import import_files
from kalam.application.plan import PlanService
from kalam.application.plan_import import import_plan
from kalam.application.plan_view import to_plain
from kalam.application.ranking import SearchMode, uses_vectors
from kalam.application.search import search, similar
from kalam.application.workflow_engine import MissingInputError, StepFailedError
from kalam.application.workflow_runs import UnknownWorkflowError, load_workflow, run_workflow, seed_defaults
from kalam.application.workflows import (
    IngestAbortedError,
    add_videos,
    copy_transcripts,
    cover_text,
    embed_chunks,
    emit_latin_terms,
    emit_library,
    emit_passages,
    emit_stats,
    evaluate,
    find_phrases,
    index_videos,
    remove_video,
)
from kalam.config import (
    DATABASE_URL_VAR,
    RESOURCES,
    ConfigError,
    access_password,
    allowed_hosts,
    content_dir,
    data_dir,
    database_url,
    is_local_only,
    require_safe_exposure,
    spoken_language,
    videos_at_once,
)
from kalam.domain.evaluation import load_queries
from kalam.domain.models import Collection
from kalam.domain.settings import Language, VideosAtOnce
from kalam.domain.workflow import Destination, InvalidWorkflowError
from kalam.output import Output
from kalam.setup import commands as setup_commands
from kalam.setup.checks import CheckError, safe_reason
from kalam.setup.envfile import UnwritableValueError
from kalam.setup.stack import DockerError

EVAL_QUERIES = RESOURCES / "eval" / "queries.jsonl"
CHOICE_FROM_SETTINGS = "default: your settings"
DEFAULT_SAMPLE_COUNT = 260
DEFAULT_SAMPLE_SEED = "kalam-eval-1"
SAMPLE_MIN_WORDS = 20
DEFAULT_RESULT_LIMIT = 10
DEFAULT_FIND_LIMIT = 3
DEFAULT_LATIN_MIN = 2
STDIN_FILE = "-"
LOCAL_HOST = "127.0.0.1"
DEFAULT_API_PORT = 3551
DEFAULT_MCP_PORT = 3553
MCP_STDIO = "stdio"
MCP_HTTP = "streamable-http"
MCP_TRANSPORTS = (MCP_STDIO, MCP_HTTP)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kalam")
    parser.add_argument("--data-dir", type=Path, help="working files (default: KALAM_DATA_DIR)")
    parser.add_argument("--json", action="store_true", help="print one JSON event per line")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="fetch transcripts for videos, playlists or channels")
    add.add_argument("urls", nargs="+")
    add.add_argument("--language", choices=[code.value for code in Language], help=CHOICE_FROM_SETTINGS)
    add.add_argument("--own", action="store_true", help="these are my own videos, not references")
    add.add_argument("--whisper", action="store_true", help="transcribe on Workers AI when no caption exists")
    add.add_argument(
        "--concurrency", type=int, choices=[int(n) for n in VideosAtOnce], help=CHOICE_FROM_SETTINGS
    )

    reindex = commands.add_parser("index", help="chunk new transcripts and load them into Postgres")
    reindex.add_argument("--force", action="store_true", help="re-check every transcript, not only new ones")
    own = commands.add_parser("import", help="import your own caption files (srt, vtt) or recordings")
    own.add_argument("files", nargs="+", type=Path)
    own.add_argument("--language", choices=[code.value for code in Language], help=CHOICE_FROM_SETTINGS)
    own.add_argument("--title")
    own.add_argument("--model", type=EmbedModel, choices=list(EmbedModel), help=CHOICE_FROM_SETTINGS)
    own.add_argument("--dim", type=int)
    drop = commands.add_parser("remove", help="remove a video's transcript, chunks and vectors")
    drop.add_argument("video_id")
    load = commands.add_parser(
        "load-transcripts", help="copy transcript JSON files from a folder into the database"
    )
    load.add_argument("--from-dir", type=Path)
    look = commands.add_parser("find", help="where words or phrases occur in the corpus, own and reference")
    look.add_argument("phrases", nargs="+")
    look.add_argument("--limit", type=int, default=DEFAULT_FIND_LIMIT)
    covers = commands.add_parser("cover", help="which words of a draft the corpus has (ok / near / missing)")
    covers.add_argument("file", help="draft text file, or - for stdin")
    terms = commands.add_parser("latin", help="English terms the corpus uses, with counts")
    terms.add_argument("--min", type=int, default=DEFAULT_LATIN_MIN, dest="min_count")
    flows = commands.add_parser("workflow", help="list, show and run workflows")
    flow_commands = flows.add_subparsers(dest="workflow_command", required=True)
    flow_commands.add_parser("list", help="list the saved workflows")
    shown = flow_commands.add_parser("show", help="print a workflow definition as JSON")
    shown.add_argument("name")
    ran = flow_commands.add_parser("run", help="run a workflow and stream its steps")
    ran.add_argument("name")
    ran.add_argument("--input", action="append", default=[], metavar="KEY=VALUE")
    ran.add_argument("--input-file", action="append", default=[], metavar="KEY=PATH")
    translate = commands.add_parser(
        "translate", help="translate English into spoken Egyptian, looking up your corpus with tools"
    )
    translate.add_argument("file", help="English text file, or - for stdin")
    translate.add_argument(
        "--destination", choices=[d.value for d in Destination], default=Destination.DOC.value
    )
    commands.add_parser("videos", help="list indexed videos")
    commands.add_parser("count", help="transcripts on disk and what is indexed in Postgres")
    sample = commands.add_parser("eval-sample", help="export random chunks to draft eval queries from")
    sample.add_argument("--count", type=int, default=DEFAULT_SAMPLE_COUNT)
    sample.add_argument("--seed", default=DEFAULT_SAMPLE_SEED)
    embed = commands.add_parser("embed", help="embed chunks that have no vector for the model yet")
    embed.add_argument("--model", type=EmbedModel, choices=list(EmbedModel), help=CHOICE_FROM_SETTINGS)
    embed.add_argument("--dim", type=int)
    bench = commands.add_parser(
        "eval", help="score search on questions about the sample talks, or on your own"
    )
    bench.add_argument(
        "--queries", type=Path, default=EVAL_QUERIES, help="your questions, one JSON object per line"
    )
    bench.add_argument("--model", type=EmbedModel, choices=list(EmbedModel))
    bench.add_argument("--dim", type=int)
    bench.add_argument("--mode", type=SearchMode, choices=list(SearchMode), required=True)
    find = commands.add_parser("search", help="search indexed transcripts")
    find.add_argument("query")
    find.add_argument("--mode", type=SearchMode, choices=list(SearchMode), default=SearchMode.HYBRID)
    find.add_argument("--model", type=EmbedModel, choices=list(EmbedModel), help=CHOICE_FROM_SETTINGS)
    find.add_argument("--dim", type=int)
    find.add_argument("--limit", type=int, default=DEFAULT_RESULT_LIMIT)
    near = commands.add_parser("similar", help="passages close in meaning to a moment in a video")
    near.add_argument("video_id")
    near.add_argument("second", type=float)
    near.add_argument("--model", type=EmbedModel, choices=list(EmbedModel), help=CHOICE_FROM_SETTINGS)
    near.add_argument("--dim", type=int)
    near.add_argument("--limit", type=int, default=DEFAULT_RESULT_LIMIT)
    out = commands.add_parser("export", help="print one transcript as markdown or srt")
    out.add_argument("video_id")
    out.add_argument("--format", type=ExportFormat, choices=list(ExportFormat), default=ExportFormat.MARKDOWN)
    api = commands.add_parser("api", help="serve the HTTP API")
    api.add_argument("--host", default=LOCAL_HOST)
    api.add_argument("--port", type=int, default=DEFAULT_API_PORT)
    serve = commands.add_parser("mcp", help="serve search over MCP")
    serve.add_argument("--transport", choices=list(MCP_TRANSPORTS), default=MCP_STDIO)
    serve.add_argument("--host", default=LOCAL_HOST)
    serve.add_argument("--port", type=int, default=DEFAULT_MCP_PORT)
    serve.add_argument("--model", type=EmbedModel, choices=list(EmbedModel), help=CHOICE_FROM_SETTINGS)
    serve.add_argument("--dim", type=int)
    sync = commands.add_parser("sync", help="add, index and embed in one go")
    sync.add_argument("urls", nargs="+")
    sync.add_argument("--language", choices=[code.value for code in Language], help=CHOICE_FROM_SETTINGS)
    sync.add_argument("--own", action="store_true", help="these are my own videos, not references")
    sync.add_argument(
        "--concurrency", type=int, choices=[int(n) for n in VideosAtOnce], help=CHOICE_FROM_SETTINGS
    )
    sync.add_argument("--model", type=EmbedModel, choices=list(EmbedModel), help=CHOICE_FROM_SETTINGS)
    sync.add_argument("--dim", type=int)
    plan = commands.add_parser("plan", help="video series plans: import a plan document, list series")
    plan_commands = plan.add_subparsers(dest="plan_command", required=True)
    plan_import = plan_commands.add_parser("import", help="create a series from a markdown plan document")
    plan_import.add_argument("file", type=Path)
    plan_import.add_argument("--replace", action="store_true", help="overwrite a series with the same title")
    plan_commands.add_parser("list", help="list series with progress")
    commands.add_parser("migrate", help="apply database migrations")
    setup_commands.add_parsers(commands)
    return parser


def make_ingest(args: argparse.Namespace) -> Ingest:
    require_ingest_tools()
    transcriber = WorkersAiWhisper() if args.whisper else None
    return Ingest(
        YtDlpMedia(args.data_dir / "work"),
        PostgresTranscriptStore(database_url()),
        transcriber,
        Collection.OWN if args.own else Collection.REFERENCE,
    )


def run_add(args: argparse.Namespace, out: Output) -> int:
    try:
        add_videos(
            make_ingest(args),
            args.urls,
            args.language or spoken_language(),
            out.emit,
            args.concurrency or videos_at_once(),
        )
    except IngestAbortedError:
        return 1
    return 0


def run_search(args: argparse.Namespace, out: Output) -> int:
    index = PostgresChunkIndex(database_url())
    needs_vectors = uses_vectors(args.mode)
    embedder = make_embedder(args.model, args.dim) if needs_vectors else None
    vectors = PostgresVectorStore(database_url()) if needs_vectors else None
    emit_passages(search(args.query, args.mode, index, vectors, embedder, args.limit), out.emit)
    return 0


def run_similar(args: argparse.Namespace, out: Output) -> int:
    embedder = make_embedder(args.model, args.dim)
    index = PostgresChunkIndex(database_url())
    vectors = PostgresVectorStore(database_url())
    emit_passages(similar(args.video_id, args.second, index, vectors, embedder.tag, args.limit), out.emit)
    return 0


def run_export(args: argparse.Namespace, out: Output) -> int:
    store = PostgresTranscriptStore(database_url())
    out.text(export(store.load(args.video_id), args.format))
    return 0


def run_api(args: argparse.Namespace) -> int:
    require_safe_exposure(args.host)
    import uvicorn

    from kalam.adapters.cloudflare_workflows import CloudflareWorkflowExecutor
    from kalam.adapters.http.app import create_app
    from kalam.adapters.http.services import build_services
    from kalam.adapters.http.uploads import delete_job_uploads
    from kalam.adapters.http.works import build_work
    from kalam.adapters.postgres.connection import keep_warm
    from kalam.application.jobs import JobRunner, ThreadExecutor
    from kalam.config import max_upload_mb, workflow_names

    services = build_services(args.data_dir, EVAL_QUERIES, content_dir())
    executor = ThreadExecutor(
        services.jobs,
        lambda job: build_work(job, services),
        clean_up=lambda job: delete_job_uploads(job, services.imports_dir),
    )
    names = workflow_names()
    remote = CloudflareWorkflowExecutor(services.jobs, names) if names else None
    by_kind = {kind: remote for kind in names} if remote else {}
    runner = JobRunner(services.jobs, executor, by_kind)
    url = database_url()
    app = create_app(
        services,
        runner,
        lambda: keep_warm(url),
        allowed_hosts(),
        access_password(),
        is_local_only(),
        max_upload_mb(),
    )
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def run_plan(args: argparse.Namespace) -> int:
    plan = PlanService(PostgresPlanStore(database_url()))
    if args.plan_command == "import":
        result = import_plan(plan, args.file.read_text(encoding="utf-8"), args.replace)
        print(json.dumps(to_plain(result), ensure_ascii=False))
        return 0
    for series in plan.all_series():
        tree = plan.tree(series.id)
        print(
            json.dumps(
                {**to_plain(series), "episodes": len(tree.episodes), "progress": tree.progress()},
                ensure_ascii=False,
            )
        )
    return 0


def run_mcp(args: argparse.Namespace) -> int:
    server = build_server(
        PostgresChunkIndex(database_url()),
        PostgresVectorStore(database_url()),
        make_embedder(args.model, args.dim),
        PostgresTranscriptStore(database_url()),
        PostgresLexicon(database_url()),
        PlanService(PostgresPlanStore(database_url())),
        PostgresChannelTags(database_url()),
        PostgresTermSheet(database_url()),
        PostgresPaceSource(database_url()),
        PostgresSpeakerStore(database_url()),
    )
    if args.transport == MCP_STDIO:
        server.run()
        return 0

    import uvicorn

    require_safe_exposure(args.host)
    app = mcp_http_app(server, allowed_hosts(), access_password(), is_local_only())
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def run_index(args: argparse.Namespace, out: Output, force: bool = False) -> int:
    index_videos(PostgresTranscriptStore(database_url()), PostgresChunkIndex(database_url()), out.emit, force)
    return 0


def run_embed(args: argparse.Namespace, out: Output) -> int:
    embed_chunks(PostgresVectorStore(database_url()), make_embedder(args.model, args.dim), out.emit)
    return 0


def run_sync(args: argparse.Namespace, out: Output) -> int:
    try:
        add_videos(
            make_ingest(argparse.Namespace(**vars(args), whisper=False)),
            args.urls,
            args.language or spoken_language(),
            out.emit,
            args.concurrency or videos_at_once(),
        )
    except IngestAbortedError:
        return 1
    run_index(args, out)
    return run_embed(args, out)


def run_eval_sample(args: argparse.Namespace) -> int:
    chunks = PostgresChunkIndex(database_url()).sample(args.count, args.seed, SAMPLE_MIN_WORDS)
    target = args.data_dir / "eval" / "chunk_sample.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    rows = (
        {"video_id": c.video_id, "start": round(c.start, 1), "end": round(c.end, 1), "text": c.text}
        for c in chunks
    )
    target.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows), encoding="utf-8")
    print(f"wrote {len(chunks)} chunks to {target}")
    return 0


def run_eval(args: argparse.Namespace, out: Output) -> int:
    embedder, vectors = None, None
    if uses_vectors(args.mode):
        embedder = make_embedder(args.model, args.dim)
        vectors = PostgresVectorStore(database_url())
    queries = load_queries(args.queries)
    evaluate(queries, args.mode, PostgresChunkIndex(database_url()), vectors, embedder, out.emit)
    return 0


def run_import(args: argparse.Namespace, out: Output) -> int:
    store = PostgresTranscriptStore(database_url())
    import_files(
        args.files, args.language or spoken_language(), args.title, store, WorkersAiWhisper(), out.emit
    )
    run_index(args, out)
    return run_embed(args, out)


def run_remove(args: argparse.Namespace, out: Output) -> int:
    store = PostgresTranscriptStore(database_url())
    remove_video(store, PostgresChunkIndex(database_url()), args.video_id, out.emit)
    return 0


def run_load_transcripts(args: argparse.Namespace, out: Output) -> int:
    source = JsonTranscriptStore(args.from_dir or args.data_dir / "transcripts")
    copy_transcripts(source, PostgresTranscriptStore(database_url()), out.emit)
    return 0


def run_find(args: argparse.Namespace, out: Output) -> int:
    find_phrases(PostgresLexicon(database_url()), args.phrases, args.limit, out.emit)
    return 0


def run_cover(args: argparse.Namespace, out: Output) -> int:
    draft = sys.stdin.read() if args.file == STDIN_FILE else Path(args.file).read_text(encoding="utf-8")
    cover_text(PostgresLexicon(database_url()), draft, out.emit)
    return 0


def run_latin(args: argparse.Namespace, out: Output) -> int:
    emit_latin_terms(PostgresLexicon(database_url()), args.min_count, out.emit)
    return 0


def read_inputs(args: argparse.Namespace) -> dict[str, str]:
    inputs = dict(pair.split("=", 1) for pair in args.input)
    for pair in args.input_file:
        key, path = pair.split("=", 1)
        inputs[key] = Path(path).read_text(encoding="utf-8")
    return inputs


def start_workflow(name: str, inputs: dict[str, str], out: Output) -> int:
    store = PostgresWorkflowStore(database_url())
    seed_defaults(store, content_dir())
    run_workflow(make_engine(), store, load_workflow(store, name), inputs, out.emit)
    return 0


def run_workflow_command(args: argparse.Namespace, out: Output) -> int:
    store = PostgresWorkflowStore(database_url())
    seed_defaults(store, content_dir())
    if args.workflow_command == "list":
        for raw in store.definitions():
            print(f"{raw['name']:24} {raw.get('title', '')}  ({len(raw['steps'])} steps)")
        return 0
    if args.workflow_command == "show":
        print(json.dumps(load_workflow(store, args.name).raw, ensure_ascii=False, indent=2))
        return 0
    return start_workflow(args.name, read_inputs(args), out)


def run_translate(args: argparse.Namespace, out: Output) -> int:
    english = sys.stdin.read() if args.file == STDIN_FILE else Path(args.file).read_text(encoding="utf-8")
    from kalam.adapters.postgres.lexicon import PostgresLexicon
    from kalam.adapters.postgres.vectors import PostgresVectorStore
    from kalam.adapters.workers_ai_llm import WorkersAiLlm
    from kalam.application.tools import corpus_tools
    from kalam.application.translate import load_translate_config, translate
    from kalam.config import llm_model

    url = database_url()
    lexicon = PostgresLexicon(url)
    tools = corpus_tools(
        PostgresChunkIndex(url), PostgresVectorStore(url), make_embedder(None, None), lexicon
    )
    config = load_translate_config(content_dir())
    translate(english, Destination(args.destination), WorkersAiLlm(), tools, config, llm_model(), out.emit)
    return 0


def run_videos(out: Output) -> int:
    emit_library(PostgresChunkIndex(database_url()), out.emit)
    return 0


def run_count(args: argparse.Namespace, out: Output) -> int:
    emit_stats(PostgresTranscriptStore(database_url()), PostgresChunkIndex(database_url()), out.emit)
    return 0


def run_migrate() -> int:
    from alembic import command
    from alembic.config import Config

    migrations = Path(__file__).resolve().parent / "migrations"
    config = Config()
    config.set_main_option("script_location", str(migrations).replace("%", "%%"))
    command.upgrade(config, "head")
    return 0


def dispatch(args: argparse.Namespace, out: Output) -> int:
    if args.command in setup_commands.COMMANDS:
        return setup_commands.run(args, out)
    args.data_dir = args.data_dir or data_dir()
    handlers = {
        "add": lambda: run_add(args, out),
        "sync": lambda: run_sync(args, out),
        "index": lambda: run_index(args, out, args.force),
        "embed": lambda: run_embed(args, out),
        "search": lambda: run_search(args, out),
        "similar": lambda: run_similar(args, out),
        "export": lambda: run_export(args, out),
        "eval": lambda: run_eval(args, out),
        "videos": lambda: run_videos(out),
        "workflow": lambda: run_workflow_command(args, out),
        "translate": lambda: run_translate(args, out),
        "find": lambda: run_find(args, out),
        "cover": lambda: run_cover(args, out),
        "latin": lambda: run_latin(args, out),
        "import": lambda: run_import(args, out),
        "remove": lambda: run_remove(args, out),
        "load-transcripts": lambda: run_load_transcripts(args, out),
        "count": lambda: run_count(args, out),
        "plan": lambda: run_plan(args),
        "mcp": lambda: run_mcp(args),
        "api": lambda: run_api(args),
        "migrate": run_migrate,
        "eval-sample": lambda: run_eval_sample(args),
    }
    return handlers[args.command]()


def main(argv: list[str] | None = None) -> int:
    os.environ["PATH"] = os.pathsep.join((sysconfig.get_path("scripts"), os.environ.get("PATH", "")))
    args = build_parser().parse_args(argv)
    out = Output(args.json)
    try:
        return dispatch(args, out)
    except (
        ConfigError,
        StepFailedError,
        MissingInputError,
        UnknownWorkflowError,
        InvalidWorkflowError,
        CheckError,
        DockerError,
        UnwritableValueError,
    ) as error:
        out.emit(EventKind.ERROR, {"message": str(error)})
        return 1
    except OperationalError as error:
        reason = safe_reason(error.orig or error, os.environ.get(DATABASE_URL_VAR, ""))
        out.emit(
            EventKind.ERROR, {"message": f"the database in {DATABASE_URL_VAR} does not answer: {reason}"}
        )
        return 1
