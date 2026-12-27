from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import TeleprompterScriptRow
from kalam.domain.teleprompter import Script, StaleRevisionError, TeleprompterError, UnknownScriptError


def script_of(row: TeleprompterScriptRow) -> Script:
    return Script(row.slug, row.title, row.manifest, row.revision, row.episode_id, row.updated_at)


class PostgresScriptStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def scripts(self) -> list[Script]:
        with Session(self.engine) as session:
            rows = session.scalars(
                select(TeleprompterScriptRow).order_by(TeleprompterScriptRow.updated_at.desc())
            )
            return [script_of(row) for row in rows]

    def script(self, slug: str) -> Script | None:
        with Session(self.engine) as session:
            row = session.get(TeleprompterScriptRow, slug)
            return script_of(row) if row else None

    def by_episode(self, episode_id: str) -> Script | None:
        with Session(self.engine) as session:
            row = session.scalar(
                select(TeleprompterScriptRow).where(TeleprompterScriptRow.episode_id == episode_id)
            )
            return script_of(row) if row else None

    def create(self, script: Script) -> Script:
        row = TeleprompterScriptRow(
            slug=script.slug, title=script.title, manifest=script.manifest, episode_id=script.episode_id
        )
        try:
            with Session(self.engine) as session, session.begin():
                session.add(row)
        except IntegrityError as error:
            raise TeleprompterError(f"script {script.slug} already exists or its episode is taken") from error
        return self.script(script.slug) or script

    def save(self, slug: str, manifest: dict[str, Any], revision: int) -> Script:
        statement = (
            update(TeleprompterScriptRow)
            .where(TeleprompterScriptRow.slug == slug, TeleprompterScriptRow.revision == revision)
            .values(
                manifest=manifest,
                title=manifest["title"],
                revision=TeleprompterScriptRow.revision + 1,
                updated_at=func.now(),
            )
            .returning(TeleprompterScriptRow)
        )
        with Session(self.engine) as session, session.begin():
            row = session.scalar(statement)
            if row is not None:
                return script_of(row)
            if session.get(TeleprompterScriptRow, slug) is None:
                raise UnknownScriptError(slug)
        raise StaleRevisionError(f"script {slug} changed since revision {revision}")

    def link(self, slug: str, episode_id: str | None) -> Script:
        statement = (
            update(TeleprompterScriptRow)
            .where(TeleprompterScriptRow.slug == slug)
            .values(episode_id=episode_id, updated_at=func.now())
            .returning(TeleprompterScriptRow)
        )
        with Session(self.engine) as session, session.begin():
            row = session.scalar(statement)
            if row is None:
                raise UnknownScriptError(slug)
            return script_of(row)

    def delete(self, slug: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(TeleprompterScriptRow).where(TeleprompterScriptRow.slug == slug))
