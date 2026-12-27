from typing import Protocol

from kalam.domain.jobs import Job


class JobExecutor(Protocol):
    def start(self, job: Job) -> None: ...

    def cancel(self, job_id: str) -> None: ...
