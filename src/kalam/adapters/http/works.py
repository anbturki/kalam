from pathlib import Path

from kalam.adapters.embedders import EmbedModel
from kalam.adapters.http.schemas import JobRequest
from kalam.adapters.http.services import Services
from kalam.application.events import Emit
from kalam.application.jobs import Work
from kalam.application.own_files import import_files
from kalam.application.ranking import uses_vectors
from kalam.application.tools import corpus_tools
from kalam.application.translate import translate
from kalam.application.workflow_runs import load_workflow, run_workflow
from kalam.application.indexing import OnIndexed, ignore_indexed
from kalam.application.speakers import record_turns
from kalam.application.workflows import add_videos, embed_chunks, evaluate, index_videos
from kalam.config import embed_model
from kalam.domain.jobs import Job, JobKind
from kalam.domain.translate_edits import TranslationRecord
from kalam.domain.workflow import Destination


def build_work(job: Job, services: Services) -> Work:
    if job.kind is JobKind.IMPORT:
        return import_work(job.request, services)
    if job.kind is JobKind.TRANSLATE:
        return translate_work(job.id, job.request, services)
    if job.kind is JobKind.WORKFLOW:
        return workflow_work(job.id, job.request, services)
    return pipeline_work(job.kind, JobRequest.model_validate(job.request), services)


def turn_recorder(services: Services) -> OnIndexed:
    return record_turns(services.speakers) if services.speakers is not None else ignore_indexed


def pipeline_work(kind: JobKind, request: JobRequest, services: Services) -> Work:
    def add(emit: Emit) -> None:
        add_videos(
            services.ingest_for(request.whisper, request.own),
            request.urls,
            request.language,
            emit,
            request.concurrency,
        )

    def index(emit: Emit) -> None:
        with services.pipeline_lock:
            index_videos(services.store, services.index, emit, on_indexed=turn_recorder(services))

    def embed(emit: Emit) -> None:
        with services.pipeline_lock:
            embed_chunks(services.vectors, services.embedder_for(request.model), emit)

    def sync(emit: Emit) -> None:
        add(emit)
        index(emit)
        embed(emit)

    def run_eval(emit: Emit) -> None:
        embedder = services.embedder_for(request.model) if uses_vectors(request.mode) else None
        vectors = services.vectors if embedder else None
        evaluate(services.queries(), request.mode, services.index, vectors, embedder, emit)

    works = {
        JobKind.ADD: add,
        JobKind.INDEX: index,
        JobKind.EMBED: embed,
        JobKind.SYNC: sync,
        JobKind.EVAL: run_eval,
    }
    return works[kind]


def import_work(request: dict[str, object], services: Services) -> Work:
    files = [Path(str(path)) for path in request["files"]]  # type: ignore[attr-defined]
    language = str(request["language"])
    title = request.get("title")
    model = EmbedModel(str(request["model"]))

    def work(emit: Emit) -> None:
        import_files(
            files, language, str(title) if title else None, services.store, services.transcriber(), emit
        )
        with services.pipeline_lock:
            index_videos(services.store, services.index, emit, on_indexed=turn_recorder(services))
            embed_chunks(services.vectors, services.embedder_for(model), emit)

    return work


def workflow_work(job_id: str, request: dict[str, object], services: Services) -> Work:
    workflow = load_workflow(services.workflows, str(request["workflow"]))
    inputs = {str(key): str(value) for key, value in request["inputs"].items()}  # type: ignore[attr-defined]

    def work(emit: Emit) -> None:
        run_workflow(services.engine, services.workflows, workflow, inputs, emit, job_id)

    return work


def translate_work(job_id: str, request: dict[str, object], services: Services) -> Work:
    english = str(request["english"])
    destination = Destination(str(request["destination"]))

    def work(emit: Emit) -> None:
        assert services.chat and services.lexicon and services.translate_config
        tools = corpus_tools(
            services.index, services.vectors, services.embedder_for(embed_model()), services.lexicon
        )
        result = translate(
            english, destination, services.chat, tools, services.translate_config, services.llm_model, emit
        )
        if services.history:
            services.history.add(TranslationRecord(job_id, english, destination.value, result))

    return work
