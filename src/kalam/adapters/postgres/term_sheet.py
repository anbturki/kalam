from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import TermRow
from kalam.domain.terms import Term, TermStatus, term_key


def term_of(row: TermRow) -> Term:
    return Term(
        english=row.english,
        spoken=row.spoken,
        written=row.written,
        gloss=row.gloss,
        status=TermStatus(row.status),
        first_video=row.first_video,
        avoid=tuple(row.avoid),
    )


class PostgresTermSheet:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def save(self, term: Term) -> None:
        values = {
            "key": term.key,
            "english": term.english,
            "spoken": term.spoken,
            "written": term.written,
            "gloss": term.gloss,
            "status": term.status.value,
            "first_video": term.first_video,
            "avoid": list(term.avoid),
        }
        statement = insert(TermRow).values(**values)
        statement = statement.on_conflict_do_update(
            index_elements=[TermRow.key], set_={**values, "updated_at": func.now()}
        )
        with Session(self.engine) as session, session.begin():
            session.execute(statement)

    def all(self) -> list[Term]:
        with Session(self.engine) as session:
            return [term_of(row) for row in session.scalars(select(TermRow).order_by(TermRow.key))]

    def delete(self, english: str) -> bool:
        with Session(self.engine) as session, session.begin():
            result = session.execute(delete(TermRow).where(TermRow.key == term_key(english)))
            return result.rowcount > 0
