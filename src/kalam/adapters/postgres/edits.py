from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import TranslationEditRow
from kalam.domain.translate_edits import EditSource, TranslationEdit


def edit_of(row: TranslationEditRow) -> TranslationEdit:
    return TranslationEdit(
        id=row.id,
        job_id=row.job_id,
        english=row.english,
        context=row.context,
        from_word=row.from_word,
        to_word=row.to_word,
        source=EditSource(row.source),
        before_text=row.before_text,
        after_text=row.after_text,
        created_at=row.created_at.isoformat(),
    )


class PostgresEditLog:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def add(self, edit: TranslationEdit) -> TranslationEdit:
        row = TranslationEditRow(
            id=edit.id,
            job_id=edit.job_id,
            english=edit.english,
            context=edit.context,
            from_word=edit.from_word,
            to_word=edit.to_word,
            source=edit.source.value,
            before_text=edit.before_text,
            after_text=edit.after_text,
        )
        with Session(self.engine) as session, session.begin():
            session.add(row)
            session.flush()
            session.refresh(row)
            return edit_of(row)

    def remove(self, edit_id: str) -> bool:
        with Session(self.engine) as session, session.begin():
            return (
                session.execute(delete(TranslationEditRow).where(TranslationEditRow.id == edit_id)).rowcount
                > 0
            )

    def recent(self, limit: int, job_id: str | None = None) -> list[TranslationEdit]:
        query = select(TranslationEditRow).order_by(TranslationEditRow.created_at.desc()).limit(limit)
        if job_id:
            query = query.where(TranslationEditRow.job_id == job_id)
        with Session(self.engine) as session:
            return [edit_of(row) for row in session.scalars(query)]
