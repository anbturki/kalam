import os
import uuid

import pytest

from kalam.adapters.postgres.jobs import PostgresJobStore
from kalam.adapters.postgres.tables import JobRow
from kalam.domain.jobs import Job, JobKind, JobStatus

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="needs DATABASE_URL")


@pytest.fixture
def store():
    from kalam.config import database_url

    store = PostgresJobStore(database_url())
    job_id = uuid.uuid4().hex
    store.create(Job(job_id, JobKind.EMBED, "integration test", {"model": "bge-m3"}))
    yield store, job_id
    from sqlalchemy.orm import Session

    with Session(store.engine) as session, session.begin():
        session.execute(JobRow.__table__.delete().where(JobRow.id == job_id))


def test_events_are_ordered_and_a_repeated_step_key_is_stored_once(store):
    jobs, job_id = store
    jobs.append_event(job_id, {"event": "a"}, {"done": 1, "total": 2})
    jobs.append_event(job_id, {"event": "b"}, None, "step-1")
    jobs.append_event(job_id, {"event": "b"}, None, "step-1")
    jobs.append_event(job_id, {"event": "c"}, None)

    assert [event["event"] for event in jobs.events_after(job_id, 0)] == ["a", "b", "c"]
    assert jobs.get(job_id).event_count == 3
    assert jobs.get(job_id).progress == {"done": 1, "total": 2}


def test_status_changes_stamp_the_times(store):
    jobs, job_id = store
    jobs.set_status(job_id, JobStatus.RUNNING)
    jobs.set_status(job_id, JobStatus.FAILED, "boom")

    job = jobs.get(job_id)
    assert job.started_at is not None
    assert job.finished_at is not None
    assert job.error == "boom"
