import threading
import time

from job_fakes import MemoryJobStore

from kalam.application.events import Emit, EventKind
from kalam.application.jobs import INTERRUPTED, JobKind, JobRunner, JobStatus, ThreadExecutor, Work
from kalam.domain.jobs import Job


def make(works: dict[str, Work], store: MemoryJobStore | None = None) -> tuple[JobRunner, ThreadExecutor]:
    store = store or MemoryJobStore()
    executor = ThreadExecutor(store, lambda job: works[job.title])
    return JobRunner(store, executor), executor


def test_events_are_recorded_and_job_finishes():
    def work(emit: Emit) -> None:
        emit(EventKind.INDEXED, {"transcripts": 3})

    runner, executor = make({"index": work})
    job = runner.submit(JobKind.INDEX, "index", {})
    executor.wait()

    assert runner.get(job.id).status is JobStatus.DONE
    assert runner.events_after(job.id, 0) == [{"event": "indexed", "transcripts": 3}]
    assert runner.events_after(job.id, 1) == []


def test_failure_becomes_a_failed_job_with_an_error_event():
    def work(emit: Emit) -> None:
        raise RuntimeError("boom")

    runner, executor = make({"embed": work})
    job = runner.submit(JobKind.EMBED, "embed", {})
    executor.wait()

    finished = runner.get(job.id)
    assert finished.status is JobStatus.FAILED
    assert finished.error == "boom"
    assert runner.events_after(job.id, 0) == [{"event": "error", "message": "boom"}]


def test_progress_follows_listed_and_video_events():
    def work(emit: Emit) -> None:
        emit(EventKind.LISTED, {"count": 3})
        emit(EventKind.VIDEO, {"outcome": "stored"})
        emit(EventKind.VIDEO, {"outcome": "skipped"})

    runner, executor = make({"add": work})
    job = runner.submit(JobKind.ADD, "add", {})
    executor.wait()

    assert runner.get(job.id).progress == {"done": 2, "total": 3}


def test_a_cancelled_job_stops_at_its_next_event():
    started = threading.Event()
    proceed = threading.Event()

    def work(emit: Emit) -> None:
        emit(EventKind.LISTED, {"count": 5})
        started.set()
        proceed.wait()
        emit(EventKind.VIDEO, {"outcome": "stored"})

    runner, executor = make({"add": work})
    job = runner.submit(JobKind.ADD, "add", {})
    started.wait()
    runner.cancel(job.id)
    proceed.set()
    executor.wait()

    assert runner.get(job.id).status is JobStatus.CANCELLED
    assert runner.events_after(job.id, 0) == [{"event": "listed", "count": 5}]


def test_unfinished_jobs_resume_after_a_restart_and_others_are_failed():
    store = MemoryJobStore()
    store.create(Job("a", JobKind.ADD, "a", {"urls": ["u"]}, status=JobStatus.RUNNING))
    store.create(Job("b", JobKind.WORKFLOW, "b", {}, status=JobStatus.RUNNING))
    ran: list[str] = []
    runner, executor = make({"a": lambda emit: ran.append("a")}, store)

    runner.resume()
    executor.wait()

    assert ran == ["a"]
    assert runner.get("a").status is JobStatus.DONE
    assert runner.events_after("a", 0)[0] == {"event": "resumed"}
    assert runner.get("b").status is JobStatus.FAILED
    assert runner.get("b").error == INTERRUPTED


def test_a_job_kind_can_run_on_a_different_executor():
    class Recording:
        def __init__(self) -> None:
            self.started: list[str] = []
            self.cancelled: list[str] = []

        def start(self, job: Job) -> None:
            self.started.append(job.id)

        def cancel(self, job_id: str) -> None:
            self.cancelled.append(job_id)

    store = MemoryJobStore()
    remote = Recording()
    local = ThreadExecutor(store, lambda job: lambda emit: None)
    runner = JobRunner(store, local, {JobKind.EMBED: remote})

    job = runner.submit(JobKind.EMBED, "embed", {})
    runner.cancel(job.id)

    assert remote.started == [job.id]
    assert remote.cancelled == [job.id]


def test_an_event_with_a_step_key_is_stored_once():
    store = MemoryJobStore()
    store.create(Job("a", JobKind.EMBED, "a", {}))

    store.append_event("a", {"event": "embedded"}, None, "embed-batch-1")
    store.append_event("a", {"event": "embedded"}, None, "embed-batch-1")
    store.append_event("a", {"event": "embedded"}, None, "embed-batch-2")

    assert store.get("a").event_count == 2


def test_resume_leaves_jobs_owned_by_another_executor_alone():
    class Remote:
        def start(self, job: Job) -> None:
            raise AssertionError("must not restart")

        def cancel(self, job_id: str) -> None:
            return None

    store = MemoryJobStore()
    store.create(Job("e", JobKind.EMBED, "e", {}, status=JobStatus.RUNNING))
    runner = JobRunner(store, ThreadExecutor(store, lambda job: lambda emit: None), {JobKind.EMBED: Remote()})

    runner.resume()

    assert runner.get("e").status is JobStatus.RUNNING


def test_a_resumed_job_counts_each_video_once_across_runs():
    store = MemoryJobStore()
    store.create(Job("a", JobKind.ADD, "a", {"urls": ["u"]}, status=JobStatus.RUNNING))
    listed = {"url": "u", "count": 4, "stored": ["v1"]}
    store.append_event("a", {"event": "listed", **listed}, {"done": 1, "total": 4})
    store.append_event(
        "a", {"event": "video", "video_id": "v2", "outcome": "no-captions"}, {"done": 2, "total": 4}
    )

    def rerun(emit: Emit) -> None:
        emit(EventKind.LISTED, listed)
        emit(EventKind.VIDEO, {"video_id": "v2", "outcome": "no-captions"})
        emit(EventKind.VIDEO, {"video_id": "v3", "outcome": "stored"})

    runner, executor = make({"a": rerun}, store)
    runner.resume()
    executor.wait()

    assert runner.get("a").progress == {"done": 3, "total": 4}


def test_identical_active_sync_returns_the_running_job():
    gate = threading.Event()

    def work(emit: Emit) -> None:
        gate.wait(timeout=5)

    runner, executor = make({"https://youtube.com/@x": work})
    request = {"urls": ["https://youtube.com/@x"], "language": "ar"}
    first = runner.submit(JobKind.SYNC, "https://youtube.com/@x", request)
    second = runner.submit(
        JobKind.SYNC, "https://youtube.com/@x", {**request, "urls": ["https://youtube.com/@x/"]}
    )
    gate.set()
    executor.wait()

    assert second.id == first.id
    assert len(runner.all()) == 1


def test_same_sync_is_accepted_again_once_finished():
    runner, executor = make({"https://youtube.com/@x": lambda emit: None})
    request = {"urls": ["https://youtube.com/@x"], "language": "ar"}
    first = runner.submit(JobKind.SYNC, "https://youtube.com/@x", request)
    deadline = time.monotonic() + 5
    while runner.get(first.id).status is not JobStatus.DONE and time.monotonic() < deadline:
        time.sleep(0.01)
    second = runner.submit(JobKind.SYNC, "https://youtube.com/@x", request)
    executor.wait()

    assert second.id != first.id
