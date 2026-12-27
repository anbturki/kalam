from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect, retry_dropped
from kalam.adapters.postgres.tables import TranslationRow
from kalam.domain.translate_edits import TranslationRecord


class PostgresTranslationHistory:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    @retry_dropped
    def add(self, record: TranslationRecord) -> None:
        statement = insert(TranslationRow).values(
            id=record.id, english=record.english, destination=record.destination, result=record.result
        )
        update = {"english": statement.excluded.english, "result": statement.excluded.result}
        with Session(self.engine) as session, session.begin():
            session.execute(statement.on_conflict_do_update(index_elements=["id"], set_=update))

    def remove(self, record_id: str) -> bool:
        with Session(self.engine) as session, session.begin():
            return session.execute(delete(TranslationRow).where(TranslationRow.id == record_id)).rowcount > 0

    def recent(self, limit: int, offset: int) -> list[TranslationRecord]:
        query = select(TranslationRow).order_by(TranslationRow.created_at.desc()).limit(limit).offset(offset)
        with Session(self.engine) as session:
            return [
                TranslationRecord(r.id, r.english, r.destination, r.result, r.created_at.isoformat())
                for r in session.scalars(query)
            ]
