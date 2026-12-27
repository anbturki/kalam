import asyncio
import urllib.error
from collections.abc import AsyncIterable, Callable, Sequence
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Path as InPath
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy.exc import DataError, DBAPIError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from kalam.adapters.embedders import EmbedModel
from kalam.adapters.http.plan_routes import plan_router
from kalam.adapters.http.read_cache import ReadCacheMiddleware
from kalam.adapters.http.access import HEALTH_PATH, AccessPasswordMiddleware
from kalam.adapters.http.hosts import BrowserRulesMiddleware, KnownHostsMiddleware
from kalam.adapters.http.schemas import (
    CheckOut,
    CueOut,
    EditIn,
    EditOut,
    JobOut,
    JobRequest,
    SnapshotOut,
    ModelsOut,
    OverviewOut,
    PassageOut,
    RunOut,
    RunRequest,
    StatsOut,
    SuggestIn,
    SuggestionOut,
    TranscriptOut,
    TranslateRequest,
    TranslationOut,
    VideoOut,
    WorkflowSummary,
)
from kalam.adapters.http.services import Services
from kalam.adapters.http.teleprompter_routes import teleprompter_router
from kalam.adapters.http.transcription import windows_request
from kalam.adapters.http.uploads import (
    IMPORTS_PATH,
    BodyLimitMiddleware,
    delete_leftovers,
    delete_uploads,
    save_uploads,
)
from kalam.adapters.preflight import run_checks
from kalam.application.export import ExportFormat, export
from kalam.application.backlog import SnapshotCache, compact_backlog
from kalam.application.jobs import JobKind, JobRunner, NotRetryableError, UnknownJobError
from kalam.application.overview import build_overview
from kalam.application.own_files import UnsupportedFileError, is_new_media
from kalam.application.ranking import SearchMode, uses_vectors
from kalam.application.search import search, similar
from kalam.application.translate_edits import SuggestRequest, suggest_alternatives
from kalam.application.workflow_runs import (
    UnknownWorkflowError,
    close_orphan_runs,
    load_workflow,
    save_workflow,
    seed_defaults,
)
from kalam.application.workflows import remove_video
from kalam.config import (
    DEFAULT_MAX_UPLOAD_MB,
    LOCAL_HOSTS,
    ConfigError,
    embed_model,
    spoken_language,
    videos_at_once,
)
from kalam.domain.plan import PlanError, UnknownPlanItemError
from kalam.domain.plan_import import PlanDocumentError
from kalam.domain.settings import Language
from kalam.domain.teleprompter import StaleRevisionError, TeleprompterError, UnknownScriptError
from kalam.domain.translate_edits import TranslationEdit
from kalam.domain.workflow import InvalidWorkflowError, WorkflowDef, parse_workflow

DEFAULT_LIMIT = 10
MAX_LIMIT = 50
MAX_OFFSET = 1_000_000
POLL_SECONDS = 1.0
RETRY_AFTER_SECONDS = 2
GZIP_MIN_BYTES = 1024
BACKLOG_EVENT = "backlog"
# https://www.postgresql.org/docs/current/errcodes-appendix.html
ALREADY_THERE = "23"
BAD_VALUES = ("22", "42804", "54")


JobId = Annotated[str, InPath(pattern=r"^[\w-]+$")]
Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]
Offset = Annotated[int, Query(ge=0, le=MAX_OFFSET)]


WARM_EVERY_SECONDS = 60


async def keep_warm(warm: Callable[[], None]) -> None:
    while True:
        await asyncio.to_thread(warm)
        await asyncio.sleep(WARM_EVERY_SECONDS)


def job_title(request: JobRequest) -> str:
    if request.urls:
        return request.urls[0]
    return request.kind.value


def create_app(
    services: Services,
    runner: JobRunner,
    warm: Callable[[], None] | None = None,
    hosts: Sequence[str] = LOCAL_HOSTS,
    password: str | None = None,
    local_only: bool = False,
    max_upload_mb: int = DEFAULT_MAX_UPLOAD_MB,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        seed_defaults(services.workflows, services.workflows_dir)
        close_orphan_runs(services.workflows, services.jobs)
        runner.resume()
        delete_leftovers(services.imports_dir)
        keepalive = asyncio.create_task(keep_warm(warm)) if warm else None
        yield
        if keepalive:
            keepalive.cancel()

    snapshots = SnapshotCache()
    app = FastAPI(title="kalam", lifespan=lifespan)
    app.add_middleware(ReadCacheMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=GZIP_MIN_BYTES)
    app.add_middleware(BodyLimitMiddleware, max_upload_mb=max_upload_mb)
    if password:
        app.add_middleware(AccessPasswordMiddleware, password=password)
    app.add_middleware(KnownHostsMiddleware, allowed=hosts, local_only=local_only)
    app.add_middleware(BrowserRulesMiddleware)
    app.include_router(plan_router(services.plan))
    app.include_router(teleprompter_router(services.teleprompter))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        found = [
            f"{'.'.join(map(str, one['loc'][1:])) or one['loc'][0]}: {one['msg']}" for one in error.errors()
        ]
        return JSONResponse({"detail": "; ".join(found)}, status_code=422)

    @app.exception_handler(UnicodeEncodeError)
    @app.exception_handler(DataError)
    async def invalid_value(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse({"detail": "this value cannot be stored"}, status_code=422)

    @app.exception_handler(UnsupportedFileError)
    async def unsupported_file(request: Request, error: UnsupportedFileError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(DBAPIError)
    async def database_refused(request: Request, error: DBAPIError) -> JSONResponse:
        reason = getattr(error.orig, "sqlstate", None) or ""
        if reason.startswith(ALREADY_THERE):
            return JSONResponse({"detail": "this already exists"}, status_code=409)
        if reason.startswith(BAD_VALUES):
            return await invalid_value(request, error)
        return await database_busy(request, error)

    @app.exception_handler(PoolTimeoutError)
    async def database_busy(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(
            {"detail": "the database is busy, try again"},
            status_code=503,
            headers={"Retry-After": str(RETRY_AFTER_SECONDS)},
        )

    @app.exception_handler(UnknownPlanItemError)
    async def unknown_plan_item(request: Request, error: UnknownPlanItemError) -> JSONResponse:
        return JSONResponse({"detail": f"not found: {error}"}, status_code=404)

    @app.exception_handler(urllib.error.URLError)
    async def model_service_failed(request: Request, error: urllib.error.URLError) -> JSONResponse:
        answered = isinstance(error, urllib.error.HTTPError)
        what = f"answered with status {error.code}" if answered else "could not be reached"
        return JSONResponse({"detail": f"Cloudflare Workers AI {what}: run kalam doctor"}, status_code=502)

    @app.exception_handler(PlanError)
    @app.exception_handler(PlanDocumentError)
    async def invalid_plan(request: Request, error: ValueError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(UnknownScriptError)
    async def unknown_script(request: Request, error: UnknownScriptError) -> JSONResponse:
        return JSONResponse({"detail": f"no script {error}"}, status_code=404)

    @app.exception_handler(StaleRevisionError)
    async def stale_script(request: Request, error: StaleRevisionError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=409)

    @app.exception_handler(TeleprompterError)
    async def invalid_script(request: Request, error: TeleprompterError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(ConfigError)
    async def config_error(request: Request, error: ConfigError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=503)

    @app.exception_handler(InvalidWorkflowError)
    async def invalid_workflow(request: Request, error: InvalidWorkflowError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.get("/options")
    def options() -> ModelsOut:
        return ModelsOut(
            models=list(services.models),
            modes=list(SearchMode),
            formats=list(ExportFormat),
            languages=list(Language),
            default_model=embed_model(),
            default_language=spoken_language(),
            default_videos_at_once=videos_at_once(),
            max_upload_mb=max_upload_mb,
        )

    @app.get(HEALTH_PATH)
    def health() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/doctor")
    def doctor() -> list[CheckOut]:
        return [CheckOut.of(check) for check in run_checks()]

    @app.post(IMPORTS_PATH, status_code=202)
    async def import_uploads(
        files: Annotated[list[UploadFile], File()],
        language: Annotated[Language | None, Form()] = None,
        title: Annotated[str | None, Form()] = None,
        model: Annotated[EmbedModel | None, Form()] = None,
    ) -> list[JobOut]:
        spoken = language or spoken_language()
        chosen = model or embed_model()
        saved = await save_uploads(files, services.imports_dir)

        jobs: list[JobOut] = []
        if services.audio is not None:
            remote = [path for path in saved if is_new_media(path, services.store)]
            saved = [path for path in saved if path not in remote]
            audio = services.audio() if remote else None
            try:
                for path in remote:
                    name, windows = await asyncio.to_thread(windows_request, path, spoken.value, title, audio)
                    jobs.append(JobOut.of(runner.submit(JobKind.TRANSCRIBE, name, windows)))
            except Exception:
                delete_uploads(saved, services.imports_dir)
                raise
            finally:
                delete_uploads(remote, services.imports_dir)

        if saved:
            label = title or ", ".join(path.name for path in saved)
            request = {
                "files": [str(path) for path in saved],
                "language": spoken.value,
                "title": title,
                "model": chosen.value,
            }
            jobs.append(JobOut.of(runner.submit(JobKind.IMPORT, label, request)))
        return jobs

    @app.get("/overview")
    def overview() -> OverviewOut:
        tag = services.embedder_for(embed_model()).tag
        return OverviewOut.of(
            build_overview(
                services.store, services.index, services.vectors, services.jobs, services.workflows, tag
            )
        )

    @app.get("/busy")
    def busy() -> dict[str, int]:
        return {"jobs": len(services.jobs.unfinished())}

    @app.get("/stats")
    def stats() -> StatsOut:
        return StatsOut.of(len(services.store.ids()), services.index.stats())

    @app.get("/videos")
    def videos() -> list[VideoOut]:
        indexed = services.index.videos()
        indexed_ids = {video.id for video in indexed}
        waiting = [video for video in services.store.summaries() if video.id not in indexed_ids]
        return [VideoOut.of(video) for video in indexed] + [
            VideoOut.of(video, indexed=False) for video in waiting
        ]

    @app.get("/videos/{video_id}")
    def transcript(video_id: str) -> TranscriptOut:
        if not services.store.has(video_id):
            raise HTTPException(status_code=404, detail="video not found")
        loaded = services.store.load(video_id)
        return TranscriptOut(
            video_id=loaded.video_id,
            title=loaded.title,
            url=loaded.url,
            language=loaded.language,
            source=loaded.source.value,
            cues=[CueOut(start=c.start, end=c.end, text=c.text) for c in loaded.cues],
        )

    @app.delete("/videos/{video_id}", status_code=204)
    def remove(video_id: str) -> None:
        if not services.store.has(video_id):
            raise HTTPException(status_code=404, detail="video not found")
        remove_video(services.store, services.index, video_id, lambda kind, fields: None)

    @app.get("/videos/{video_id}/export")
    def export_video(video_id: str, format: ExportFormat = ExportFormat.MARKDOWN) -> PlainTextResponse:
        if not services.store.has(video_id):
            raise HTTPException(status_code=404, detail="video not found")
        return PlainTextResponse(export(services.store.load(video_id), format))

    @app.get("/search")
    def find(
        q: Annotated[str, Query(min_length=1)],
        mode: SearchMode = SearchMode.HYBRID,
        model: EmbedModel | None = None,
        limit: Limit = DEFAULT_LIMIT,
    ) -> list[PassageOut]:
        needs_vectors = uses_vectors(mode)
        embedder = services.embedder_for(model or embed_model()) if needs_vectors else None
        vectors = services.vectors if needs_vectors else None
        return [PassageOut.of(p) for p in search(q, mode, services.index, vectors, embedder, limit)]

    @app.get("/similar")
    def near(
        video_id: str,
        second: float,
        model: EmbedModel | None = None,
        limit: Limit = DEFAULT_LIMIT,
    ) -> list[PassageOut]:
        embedder = services.embedder_for(model or embed_model())
        found = similar(video_id, second, services.index, services.vectors, embedder.tag, limit)
        return [PassageOut.of(p) for p in found]

    @app.post("/jobs", status_code=202)
    def start_jobs(request: JobRequest) -> list[JobOut]:
        specs = (
            [request.model_copy(update={"urls": [url]}) for url in request.urls]
            if request.urls
            else [request]
        )
        jobs = [runner.submit(spec.kind, job_title(spec), spec.model_dump(mode="json")) for spec in specs]
        return [JobOut.of(job) for job in jobs]

    @app.post("/translate", status_code=202)
    def start_translate(request: TranslateRequest) -> JobOut:
        english = request.english.strip()
        if not english:
            raise HTTPException(status_code=422, detail="the English text is empty")
        title = f"Translate: {english[:80]}"
        body = {"english": english, "destination": request.destination.value}
        return JobOut.of(runner.submit(JobKind.TRANSLATE, title, body))

    @app.get("/translations")
    def list_translations(limit: Limit = MAX_LIMIT, offset: Offset = 0) -> list[TranslationOut]:
        assert services.history
        return [TranslationOut.of(record) for record in services.history.recent(limit, offset)]

    @app.delete("/translations/{record_id}", status_code=204)
    def remove_translation(record_id: str) -> None:
        assert services.history
        if not services.history.remove(record_id):
            raise HTTPException(status_code=404, detail="translation not found")

    @app.post("/translate/suggest")
    def suggest_words(request: SuggestIn) -> list[SuggestionOut]:
        assert services.chat and services.lexicon
        found = suggest_alternatives(
            services.chat, services.lexicon, services.llm_model, SuggestRequest(**request.model_dump())
        )
        return [SuggestionOut(word=s.word, note=s.note, corpus=s.corpus) for s in found]

    @app.post("/translate/edits", status_code=201)
    def log_edit(request: EditIn) -> EditOut:
        assert services.edits
        edit = TranslationEdit(id="", created_at="", **request.model_dump())
        return EditOut.of(services.edits.record(edit))

    @app.delete("/translate/edits/{edit_id}", status_code=204)
    def remove_edit(edit_id: str) -> None:
        assert services.edits
        if not services.edits.remove(edit_id):
            raise HTTPException(status_code=404, detail="edit not found")

    @app.get("/translate/edits")
    def list_edits(limit: Limit = MAX_LIMIT, job_id: str | None = None) -> list[EditOut]:
        assert services.edits
        return [EditOut.of(edit) for edit in services.edits.recent(limit, job_id)]

    @app.get("/jobs")
    def list_jobs() -> list[JobOut]:
        return [JobOut.of(job, runner.live(job)) for job in runner.all()]

    @app.get("/jobs/{job_id}")
    def get_job(job_id: str) -> JobOut:
        try:
            job = runner.get(job_id)
            return JobOut.of(job, runner.live(job))
        except UnknownJobError as error:
            raise HTTPException(status_code=404, detail="job not found") from error

    @app.get("/jobs/{job_id}/snapshot")
    def job_snapshot(job_id: str) -> SnapshotOut:
        events, cursor = snapshots.snapshot(job_id, runner.events_after)
        return SnapshotOut(events=events, cursor=cursor)

    @app.post("/jobs/{job_id}/cancel", status_code=202)
    def cancel_job(job_id: str) -> JobOut:
        try:
            return JobOut.of(runner.cancel(job_id))
        except UnknownJobError as error:
            raise HTTPException(status_code=404, detail="job not found") from error

    @app.post("/jobs/{job_id}/retry", status_code=202)
    def retry_job(job_id: str) -> JobOut:
        try:
            return JobOut.of(runner.retry(job_id))
        except UnknownJobError as error:
            raise HTTPException(status_code=404, detail="job not found") from error
        except NotRetryableError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

    def known_job(job_id: JobId) -> str:
        try:
            return runner.get(job_id).id
        except UnknownJobError as error:
            raise HTTPException(status_code=404, detail="job not found") from error

    KnownJob = Annotated[str, Depends(known_job)]

    @app.get("/jobs/{job_id}/events", response_class=EventSourceResponse)
    async def job_events(job_id: KnownJob, after: int | None = None) -> AsyncIterable[ServerSentEvent]:
        cursor = after if after is not None else 0
        if after is None:
            recorded = await asyncio.to_thread(runner.events_after, job_id, 0)
            backlog = compact_backlog(recorded)
            if backlog:
                yield ServerSentEvent(data=backlog, event=BACKLOG_EVENT)
            cursor = len(recorded)
        while True:
            events = await asyncio.to_thread(runner.events_after, job_id, cursor)
            for event in events:
                yield ServerSentEvent(data=event, event=str(event["event"]))
                cursor += 1
            job = await asyncio.to_thread(runner.get, job_id)
            if job.finished and not events:
                yield ServerSentEvent(data={"status": job.status.value}, event="end")
                return
            await asyncio.sleep(POLL_SECONDS)

    def known_workflow(name: str) -> WorkflowDef:
        try:
            return load_workflow(services.workflows, name)
        except UnknownWorkflowError as error:
            raise HTTPException(status_code=404, detail="workflow not found") from error

    def checked_inputs(workflow: WorkflowDef, supplied: dict[str, str]) -> dict[str, str]:
        values: dict[str, str] = {}
        for spec in workflow.inputs:
            value = supplied.get(spec.name, spec.default)
            if value == "":
                raise HTTPException(status_code=422, detail=f"input '{spec.name}' is required")
            if spec.options and value not in spec.options:
                raise HTTPException(
                    status_code=422, detail=f"input '{spec.name}' must be one of {list(spec.options)}"
                )
            values[spec.name] = value
        return values

    @app.get("/workflows")
    def list_workflows() -> list[WorkflowSummary]:
        return [WorkflowSummary.of(parse_workflow(raw)) for raw in services.workflows.definitions()]

    @app.get("/workflows/{name}")
    def get_workflow(name: str) -> dict:
        return known_workflow(name).raw

    @app.put("/workflows/{name}")
    def put_workflow(name: str, raw: dict) -> dict:
        if raw.get("name") != name:
            raise HTTPException(status_code=422, detail="the name in the body must match the URL")
        return save_workflow(services.workflows, raw).raw

    @app.delete("/workflows/{name}", status_code=204)
    def delete_workflow(name: str) -> None:
        known_workflow(name)
        services.workflows.delete_definition(name)

    @app.post("/workflows/{name}/runs", status_code=202)
    def start_workflow(name: str, request: RunRequest) -> JobOut:
        workflow = known_workflow(name)
        inputs = checked_inputs(workflow, request.inputs)

        title = f"{workflow.title}: {next(iter(inputs.values()), '')[:80]}"
        return JobOut.of(runner.submit(JobKind.WORKFLOW, title, {"workflow": name, "inputs": inputs}))

    @app.get("/workflow-runs")
    def list_runs(workflow: str | None = None, limit: Limit = DEFAULT_LIMIT) -> list[RunOut]:
        return [RunOut.of(record) for record in services.workflows.runs(workflow, limit)]

    @app.get("/workflow-runs/{run_id}")
    def get_run(run_id: str) -> RunOut:
        record = services.workflows.run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="run not found")
        return RunOut.of(record)

    return app
