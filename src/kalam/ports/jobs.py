from typing import Protocol

from kalam.domain.job_live import JobActivity
from kalam.domain.jobs import Job, JobStatus


class JobStore(Protocol):
    def create(self, job: Job) -> None: ...

    def get(self, job_id: str) -> Job | None: ...

    def recent(self, limit: int) -> list[Job]: ...

    def unfinished(self) -> list[Job]: ...

    def set_status(self, job_id: str, status: JobStatus, error: str | None = None) -> None: ...

    def append_event(
        self,
        job_id: str,
        data: dict[str, object],
        progress: dict[str, int] | None,
        step_key: str | None = None,
    ) -> None: ...

    def reset_progress(self, job_id: str) -> None: ...

    def events_after(self, job_id: str, cursor: int) -> list[dict[str, object]]: ...

    def activity(self, job_id: str, window: int) -> JobActivity: ...
