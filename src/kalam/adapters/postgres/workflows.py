import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import WorkflowRow, WorkflowRunRow
from kalam.domain.workflow import RunRecord, RunStatus


def record_of(row: WorkflowRunRow) -> RunRecord:
    return RunRecord(
        id=row.id,
        workflow=row.workflow,
        inputs=row.inputs,
        status=RunStatus(row.status),
        steps=row.steps,
        result=row.result,
        created_at=row.created_at.isoformat(),
    )


class PostgresWorkflowStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def definitions(self) -> list[dict]:
        with Session(self.engine) as session:
            return list(session.scalars(select(WorkflowRow.definition).order_by(WorkflowRow.name)))

    def definition(self, name: str) -> dict | None:
        with Session(self.engine) as session:
            row = session.get(WorkflowRow, name)
            return row.definition if row else None

    def save_definition(self, raw: dict) -> None:
        statement = insert(WorkflowRow).values(name=raw["name"], definition=raw)
        with Session(self.engine) as session, session.begin():
            session.execute(
                statement.on_conflict_do_update(
                    index_elements=["name"], set_={"definition": statement.excluded.definition}
                )
            )

    def delete_definition(self, name: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(WorkflowRunRow).where(WorkflowRunRow.workflow == name))
            session.execute(delete(WorkflowRow).where(WorkflowRow.name == name))

    def create_run(self, workflow: str, inputs: dict, run_id: str | None = None) -> str:
        run_id = run_id or uuid.uuid4().hex
        with Session(self.engine) as session, session.begin():
            session.add(
                WorkflowRunRow(
                    id=run_id, workflow=workflow, inputs=inputs, status=RunStatus.RUNNING.value, steps=[]
                )
            )
        return run_id

    def update_run(self, run_id: str, status: RunStatus, steps: list[dict], result: str | None) -> None:
        with Session(self.engine) as session, session.begin():
            row = session.get(WorkflowRunRow, run_id)
            if row is not None:
                row.status = status.value
                row.steps = steps
                row.result = result

    def run(self, run_id: str) -> RunRecord | None:
        with Session(self.engine) as session:
            row = session.get(WorkflowRunRow, run_id)
            return record_of(row) if row else None

    def runs(self, workflow: str | None, limit: int) -> list[RunRecord]:
        query = select(WorkflowRunRow).order_by(WorkflowRunRow.created_at.desc()).limit(limit)
        if workflow:
            query = query.where(WorkflowRunRow.workflow == workflow)
        with Session(self.engine) as session:
            return [record_of(row) for row in session.scalars(query)]
