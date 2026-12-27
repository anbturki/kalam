from kalam.domain.job_live import JobActivity
from kalam.domain.jobs import FINISHED, Job, JobStatus


class MemoryJobStore:
    def __init__(self) -> None:
        self.jobs: dict[str, Job] = {}
        self.events: dict[str, list[dict[str, object]]] = {}
        self.keys: dict[str, set[str]] = {}

    def create(self, job: Job) -> None:
        self.jobs[job.id] = job
        self.events[job.id] = []

    def get(self, job_id: str) -> Job | None:
        return self.jobs.get(job_id)

    def recent(self, limit: int) -> list[Job]:
        return list(reversed(self.jobs.values()))[:limit]

    def unfinished(self) -> list[Job]:
        return [job for job in self.jobs.values() if job.status not in FINISHED]

    def set_status(self, job_id: str, status: JobStatus, error: str | None = None) -> None:
        job = self.jobs[job_id]
        job.status = status
        if error is not None:
            job.error = error

    def append_event(
        self,
        job_id: str,
        data: dict[str, object],
        progress: dict[str, int] | None,
        step_key: str | None = None,
    ) -> None:
        if step_key is not None and step_key in self.keys.setdefault(job_id, set()):
            return
        if step_key is not None:
            self.keys[job_id].add(step_key)
        self.events[job_id].append(data)
        self.jobs[job_id].event_count += 1
        if progress is not None:
            self.jobs[job_id].progress = progress

    def reset_progress(self, job_id: str) -> None:
        self.jobs[job_id].progress = {}
        self.jobs[job_id].error = None

    def events_after(self, job_id: str, cursor: int) -> list[dict[str, object]]:
        return self.events[job_id][cursor:]

    def activity(self, job_id: str, window: int) -> JobActivity:
        fetching = [e for e in self.events.get(job_id, []) if e.get("event") == "fetching"]
        return JobActivity(None, fetching[-1] if fetching else None, [])
