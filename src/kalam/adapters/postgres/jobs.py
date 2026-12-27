from sqlalchemy import func, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect, retry_dropped
from kalam.adapters.postgres.tables import JobEventRow, JobRow
from kalam.application.events import EventKind
from kalam.application.ingest import Outcome
from kalam.domain.job_live import JobActivity
from kalam.domain.jobs import FINISHED, Job, JobKind, JobStatus


def job_of(row: JobRow) -> Job:
    return Job(
        id=row.id,
        kind=JobKind(row.kind),
        title=row.title,
        request=row.request,
        status=JobStatus(row.status),
        progress=row.progress,
        error=row.error,
        created_at=row.created_at.isoformat(),
        started_at=row.started_at.isoformat() if row.started_at else None,
        finished_at=row.finished_at.isoformat() if row.finished_at else None,
        event_count=row.event_count,
    )


ACTIVITY = text(
    """
    SELECT
        (SELECT created_at FROM job_events WHERE job_id = :job_id ORDER BY seq DESC LIMIT 1),
        (SELECT data FROM job_events
         WHERE job_id = :job_id AND data->>'event' = :fetching ORDER BY seq DESC LIMIT 1),
        (SELECT array_agg(created_at) FROM (
            SELECT created_at FROM job_events
            WHERE job_id = :job_id AND data->>'event' = :video AND data->>'outcome' = ANY(:worked)
            ORDER BY seq DESC LIMIT :window) AS recent)
    """
)


class PostgresJobStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def create(self, job: Job) -> None:
        with Session(self.engine) as session, session.begin():
            session.add(
                JobRow(
                    id=job.id,
                    kind=job.kind.value,
                    status=job.status.value,
                    title=job.title,
                    request=job.request,
                    progress=job.progress,
                )
            )

    @retry_dropped
    def get(self, job_id: str) -> Job | None:
        with Session(self.engine) as session:
            row = session.get(JobRow, job_id)
            return job_of(row) if row else None

    @retry_dropped
    def recent(self, limit: int) -> list[Job]:
        query = select(JobRow).order_by(JobRow.created_at.desc()).limit(limit)
        with Session(self.engine) as session:
            return [job_of(row) for row in session.scalars(query)]

    @retry_dropped
    def unfinished(self) -> list[Job]:
        open_states = [s.value for s in JobStatus if s not in FINISHED]
        query = select(JobRow).where(JobRow.status.in_(open_states)).order_by(JobRow.created_at)
        with Session(self.engine) as session:
            return [job_of(row) for row in session.scalars(query)]

    @retry_dropped
    def set_status(self, job_id: str, status: JobStatus, error: str | None = None) -> None:
        values: dict[str, object] = {"status": status.value}
        if status is JobStatus.RUNNING:
            values["started_at"] = func.coalesce(JobRow.started_at, func.now())
        if status in FINISHED:
            values["finished_at"] = func.now()
        if error is not None:
            values["error"] = error
        with Session(self.engine) as session, session.begin():
            session.execute(update(JobRow).where(JobRow.id == job_id).values(**values))

    @retry_dropped
    def append_event(
        self,
        job_id: str,
        data: dict[str, object],
        progress: dict[str, int] | None,
        step_key: str | None = None,
    ) -> None:
        with Session(self.engine) as session, session.begin():
            seq = session.execute(
                select(JobRow.event_count).where(JobRow.id == job_id).with_for_update()
            ).scalar_one()
            inserted = session.execute(
                insert(JobEventRow)
                .values(job_id=job_id, seq=seq, step_key=step_key, data=data)
                .on_conflict_do_nothing(constraint="job_events_job_step_key")
                .returning(JobEventRow.id)
            ).first()
            if inserted is None:
                return
            values: dict[str, object] = {"event_count": seq + 1}
            if progress is not None:
                values["progress"] = progress
            session.execute(update(JobRow).where(JobRow.id == job_id).values(**values))

    @retry_dropped
    def reset_progress(self, job_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(update(JobRow).where(JobRow.id == job_id).values(progress={}, error=None))

    @retry_dropped
    def events_after(self, job_id: str, cursor: int) -> list[dict[str, object]]:
        query = (
            select(JobEventRow.data, JobEventRow.created_at)
            .where(JobEventRow.job_id == job_id, JobEventRow.seq >= cursor)
            .order_by(JobEventRow.seq)
        )
        with Session(self.engine) as session:
            return [{**data, "at": created_at.timestamp()} for data, created_at in session.execute(query)]

    @retry_dropped
    def activity(self, job_id: str, window: int) -> JobActivity:
        params = {
            "job_id": job_id,
            "fetching": EventKind.FETCHING.value,
            "video": EventKind.VIDEO.value,
            "worked": [Outcome.STORED.value, Outcome.NO_CAPTIONS.value, Outcome.FAILED.value],
            "window": window + 1,
        }
        with Session(self.engine) as session:
            row = session.execute(ACTIVITY, params).one()
        return JobActivity(
            last_event_at=row[0].timestamp() if row[0] else None,
            fetching=row[1],
            finish_times=[stamp.timestamp() for stamp in row[2] or []],
        )
