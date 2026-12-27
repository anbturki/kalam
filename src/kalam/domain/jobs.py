from dataclasses import dataclass, field
from enum import StrEnum


class JobKind(StrEnum):
    ADD = "add"
    SYNC = "sync"
    INDEX = "index"
    EMBED = "embed"
    EVAL = "eval"
    IMPORT = "import"
    WORKFLOW = "workflow"
    TRANSCRIBE = "transcribe"
    TRANSLATE = "translate"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


FINISHED = (JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED)
RESUMABLE = (JobKind.ADD, JobKind.SYNC, JobKind.INDEX, JobKind.EMBED)
PIPELINE = (*RESUMABLE, JobKind.EVAL)
SINGLE_FLIGHT = (JobKind.ADD, JobKind.SYNC)


@dataclass
class Job:
    id: str
    kind: JobKind
    title: str
    request: dict[str, object]
    status: JobStatus = JobStatus.QUEUED
    progress: dict[str, int] = field(default_factory=dict)
    error: str | None = None
    created_at: str = ""
    started_at: str | None = None
    finished_at: str | None = None
    event_count: int = 0

    @property
    def finished(self) -> bool:
        return self.status in FINISHED
