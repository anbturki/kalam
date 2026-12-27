import threading
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor

from kalam.application.events import Emit, EventKind
from kalam.application.job_progress import ProgressTally
from kalam.domain.job_live import JobLive, live_of
from kalam.domain.jobs import FINISHED, RESUMABLE, SINGLE_FLIGHT, Job, JobKind, JobStatus
from kalam.ports.executor import JobExecutor
from kalam.ports.jobs import JobStore

__all__ = [
    "FINISHED",
    "Job",
    "JobKind",
    "JobRunner",
    "JobStatus",
    "ThreadExecutor",
    "UnknownJobError",
    "Work",
    "WorkFor",
]

Work = Callable[[Emit], None]
WorkFor = Callable[[Job], Work]

DEFAULT_WORKERS = 3
RECENT_LIMIT = 200
RATE_WINDOW = 20
INTERRUPTED = "interrupted by a restart"


class UnknownJobError(KeyError):
    pass


class NotRetryableError(ValueError):
    pass


class JobCancelledError(Exception):
    pass


def keep_everything(job: Job) -> None:
    return None


class ThreadExecutor:
    def __init__(
        self,
        store: JobStore,
        work_for: WorkFor,
        workers: int = DEFAULT_WORKERS,
        clean_up: Callable[[Job], None] = keep_everything,
    ) -> None:
        self.store = store
        self.work_for = work_for
        self.clean_up = clean_up
        self.pool = ThreadPoolExecutor(max_workers=workers)
        self.cancelled: set[str] = set()
        self.lock = threading.Lock()

    def start(self, job: Job) -> None:
        self.pool.submit(self._run_and_clean_up, job, self.work_for(job))

    def cancel(self, job_id: str) -> None:
        with self.lock:
            self.cancelled.add(job_id)

    def wait(self) -> None:
        self.pool.shutdown(wait=True)

    def _is_cancelled(self, job_id: str) -> bool:
        with self.lock:
            return job_id in self.cancelled

    def _run_and_clean_up(self, job: Job, work: Work) -> None:
        try:
            self._run(job.id, work)
        finally:
            self.clean_up(job)

    def _run(self, job_id: str, work: Work) -> None:
        if self._is_cancelled(job_id):
            self.store.set_status(job_id, JobStatus.CANCELLED)
            return
        self.store.set_status(job_id, JobStatus.RUNNING)
        tally = ProgressTally(self.store.events_after(job_id, 0))

        def emit(kind: EventKind, fields: dict[str, object]) -> None:
            if self._is_cancelled(job_id):
                raise JobCancelledError
            event = {"event": kind.value, **fields}
            tally.add(event)
            self.store.append_event(job_id, event, tally.progress())

        try:
            work(emit)
        except JobCancelledError:
            self.store.set_status(job_id, JobStatus.CANCELLED)
        except Exception as error:  # noqa: BLE001
            self.store.append_event(job_id, {"event": EventKind.ERROR.value, "message": str(error)}, None)
            self.store.set_status(job_id, JobStatus.FAILED, str(error))
        else:
            self.store.set_status(job_id, JobStatus.DONE)


RETRYABLE = (JobStatus.FAILED, JobStatus.CANCELLED)


class JobRunner:
    def __init__(
        self, store: JobStore, default: JobExecutor, by_kind: Mapping[JobKind, JobExecutor] | None = None
    ) -> None:
        self.store = store
        self.default = default
        self.by_kind = dict(by_kind or {})
        self.submit_lock = threading.Lock()

    def submit(self, kind: JobKind, title: str, request: dict[str, object]) -> Job:
        with self.submit_lock:
            running = self._running_twin(kind, request)
            if running is not None:
                return running
            job = Job(_new_id(), kind, title, request)
            self.store.create(job)
        self._executor(kind).start(job)
        return self.get(job.id)

    def _running_twin(self, kind: JobKind, request: dict[str, object]) -> Job | None:
        if kind not in SINGLE_FLIGHT:
            return None
        wanted = _fingerprint(request)
        for job in self.store.unfinished():
            if job.kind is kind and _fingerprint(job.request) == wanted:
                return job
        return None

    def resume(self) -> None:
        for job in self.store.unfinished():
            if job.kind in self.by_kind:
                continue
            if job.kind not in RESUMABLE:
                self.store.set_status(job.id, JobStatus.FAILED, INTERRUPTED)
                continue
            self.store.reset_progress(job.id)
            self.store.set_status(job.id, JobStatus.QUEUED)
            self.store.append_event(job.id, {"event": EventKind.RESUMED.value}, {})
            self._executor(job.kind).start(job)

    def retry(self, job_id: str) -> Job:
        job = self.get(job_id)
        if job.status not in RETRYABLE:
            raise NotRetryableError(f"a {job.status.value} job cannot be retried")
        if job.kind is JobKind.IMPORT:
            raise NotRetryableError("the uploaded file is not kept: add it again")
        return self.submit(job.kind, job.title, job.request)

    def cancel(self, job_id: str) -> Job:
        job = self.get(job_id)
        if not job.finished:
            self._executor(job.kind).cancel(job_id)
        return job

    def get(self, job_id: str) -> Job:
        job = self.store.get(job_id)
        if job is None:
            raise UnknownJobError(job_id)
        return job

    def all(self) -> list[Job]:
        return self.store.recent(RECENT_LIMIT)

    def live(self, job: Job) -> JobLive | None:
        if job.finished:
            return None
        activity = self.store.activity(job.id, RATE_WINDOW)
        return live_of(activity, job.progress.get("done", 0), job.progress.get("total", 0))

    def events_after(self, job_id: str, cursor: int) -> list[dict[str, object]]:
        return self.store.events_after(job_id, cursor)

    def _executor(self, kind: JobKind) -> JobExecutor:
        return self.by_kind.get(kind, self.default)


def _fingerprint(request: dict[str, object]) -> dict[str, object]:
    urls = request.get("urls")
    if not isinstance(urls, list):
        return request
    return {**request, "urls": sorted(str(url).strip().rstrip("/") for url in urls)}


def _new_id() -> str:
    import uuid

    return uuid.uuid4().hex
