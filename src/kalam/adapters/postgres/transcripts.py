from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import TranscriptRow
from kalam.domain.models import Collection, Cue, Transcript, TranscriptSource
from kalam.ports.index import VideoSummary


class PostgresTranscriptStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def has(self, video_id: str) -> bool:
        with Session(self.engine) as session:
            return session.get(TranscriptRow, video_id) is not None

    def save(self, transcript: Transcript) -> None:
        values = {
            "video_id": transcript.video_id,
            "title": transcript.title,
            "url": transcript.url,
            "channel": transcript.channel,
            "upload_date": transcript.upload_date,
            "language": transcript.language,
            "source": transcript.source.value,
            "collection": transcript.collection.value,
            "cues": [{"start": cue.start, "end": cue.end, "text": cue.text} for cue in transcript.cues],
        }
        statement = insert(TranscriptRow).values(values)
        update = {key: statement.excluded[key] for key in values if key != "video_id"}
        with Session(self.engine) as session, session.begin():
            session.execute(statement.on_conflict_do_update(index_elements=["video_id"], set_=update))

    def load(self, video_id: str) -> Transcript:
        with Session(self.engine) as session:
            row = session.get(TranscriptRow, video_id)
        if row is None:
            raise KeyError(video_id)
        return Transcript(
            video_id=row.video_id,
            title=row.title,
            url=row.url,
            channel=row.channel,
            upload_date=row.upload_date,
            language=row.language,
            source=TranscriptSource(row.source),
            cues=tuple(Cue(**cue) for cue in row.cues),
            collection=Collection(row.collection),
        )

    def ids(self) -> list[str]:
        with Session(self.engine) as session:
            return list(session.scalars(select(TranscriptRow.video_id).order_by(TranscriptRow.video_id)))

    def stored_among(self, video_ids: list[str]) -> set[str]:
        query = select(TranscriptRow.video_id).where(TranscriptRow.video_id.in_(video_ids))
        with Session(self.engine) as session:
            return set(session.scalars(query))

    def summaries(self) -> list[VideoSummary]:
        columns = (
            TranscriptRow.video_id,
            TranscriptRow.title,
            TranscriptRow.channel,
            TranscriptRow.upload_date,
            TranscriptRow.source,
            TranscriptRow.language,
        )
        with Session(self.engine) as session:
            rows = session.execute(select(*columns).order_by(TranscriptRow.video_id)).all()
        return [VideoSummary(*row, chunks=0, words=0) for row in rows]

    def delete(self, video_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(TranscriptRow).where(TranscriptRow.video_id == video_id))
