from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.scope import scoped
from kalam.adapters.postgres.tables import SEARCH_CONFIG, ChunkRow, VideoRow
from kalam.domain.models import Chunk, Collection, CorpusScope, StoredChunk, Transcript
from kalam.ports.index import IndexStats, VideoSummary

IDS_IN_SCOPE = """
    SELECT c.id
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id
    WHERE c.id = ANY(:ids) {scope}
"""


class PostgresChunkIndex:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def replace(self, transcript: Transcript, chunks: list[Chunk]) -> None:
        with Session(self.engine) as session, session.begin():
            if self._unchanged(session, transcript.video_id, chunks):
                return
            session.execute(delete(VideoRow).where(VideoRow.id == transcript.video_id))
            session.add(
                VideoRow(
                    id=transcript.video_id,
                    title=transcript.title,
                    url=transcript.url,
                    channel=transcript.channel,
                    upload_date=transcript.upload_date,
                    language=transcript.language,
                    source=transcript.source.value,
                )
            )
            session.flush()
            session.add_all(
                ChunkRow(
                    video_id=chunk.video_id,
                    idx=chunk.index,
                    start_s=chunk.start,
                    end_s=chunk.end,
                    text=chunk.text,
                    key=chunk.key,
                    word_count=len(chunk.text.split()),
                )
                for chunk in chunks
            )

    @staticmethod
    def _unchanged(session: Session, video_id: str, chunks: list[Chunk]) -> bool:
        stored = session.execute(
            select(ChunkRow.idx, ChunkRow.text).where(ChunkRow.video_id == video_id).order_by(ChunkRow.idx)
        ).all()
        return [tuple(row) for row in stored] == [(chunk.index, chunk.text) for chunk in chunks]

    def sample(self, count: int, seed: str, min_words: int) -> list[Chunk]:
        order = func.md5(func.concat(ChunkRow.id, seed))
        query = select(ChunkRow).where(ChunkRow.word_count >= min_words).order_by(order).limit(count)
        with Session(self.engine) as session:
            rows = session.scalars(query).all()
        return [Chunk(r.video_id, r.idx, r.start_s, r.end_s, r.text, r.key) for r in rows]

    def stats(self) -> IndexStats:
        with Session(self.engine) as session:
            videos = session.scalar(select(func.count()).select_from(VideoRow))
            chunks = session.scalar(select(func.count()).select_from(ChunkRow))
            words = session.scalar(select(func.coalesce(func.sum(ChunkRow.word_count), 0)))
        return IndexStats(videos or 0, chunks or 0, int(words or 0))

    def all_chunks(self) -> list[StoredChunk]:
        with Session(self.engine) as session:
            rows = session.scalars(select(ChunkRow).order_by(ChunkRow.id)).all()
        return [StoredChunk(r.id, r.video_id, r.start_s, r.end_s, r.text, r.key) for r in rows]

    def keyword_ranking(self, query_key: str, limit: int) -> list[int]:
        words = [word for word in query_key.split() if len(word) > 1]
        if not words:
            return []
        statement = text(
            f"SELECT id FROM chunks, websearch_to_tsquery('{SEARCH_CONFIG}', :q) AS query "
            "WHERE tsv @@ query ORDER BY ts_rank(tsv, query) DESC LIMIT :limit"
        )
        with Session(self.engine) as session:
            return [row[0] for row in session.execute(statement, {"q": " or ".join(words), "limit": limit})]

    def chunks_by_id(self, ids: list[int]) -> list[StoredChunk]:
        with Session(self.engine) as session:
            rows = {r.id: r for r in session.scalars(select(ChunkRow).where(ChunkRow.id.in_(ids)))}
        return [
            StoredChunk(r.id, r.video_id, r.start_s, r.end_s, r.text, r.key)
            for r in (rows[i] for i in ids if i in rows)
        ]

    def video_titles(self, video_ids: list[str]) -> dict[str, str]:
        with Session(self.engine) as session:
            rows = session.execute(select(VideoRow.id, VideoRow.title).where(VideoRow.id.in_(video_ids)))
            return {row[0]: row[1] for row in rows}

    def chunk_at(self, video_id: str, second: float) -> StoredChunk | None:
        query = (
            select(ChunkRow)
            .where(ChunkRow.video_id == video_id, ChunkRow.start_s <= second)
            .order_by(ChunkRow.start_s.desc())
            .limit(1)
        )
        with Session(self.engine) as session:
            row = session.scalars(query).first()
        return StoredChunk(row.id, row.video_id, row.start_s, row.end_s, row.text, row.key) if row else None

    def ids_in_scope(self, ids: list[int], scope: CorpusScope) -> set[int]:
        statement, params = scoped(IDS_IN_SCOPE, scope, Collection.REFERENCE.value)
        with Session(self.engine) as session:
            return {row[0] for row in session.execute(statement, {**params, "ids": ids})}

    def surrounding(self, video_id: str, start: float, count: int) -> tuple[list[str], list[str]]:
        before = (
            select(ChunkRow.text)
            .where(ChunkRow.video_id == video_id, ChunkRow.start_s < start)
            .order_by(ChunkRow.start_s.desc())
            .limit(count)
        )
        after = (
            select(ChunkRow.text)
            .where(ChunkRow.video_id == video_id, ChunkRow.start_s > start)
            .order_by(ChunkRow.start_s)
            .limit(count)
        )
        with Session(self.engine) as session:
            return list(reversed(session.scalars(before).all())), list(session.scalars(after).all())

    def videos(self) -> list[VideoSummary]:
        statement = (
            select(VideoRow, func.count(ChunkRow.id), func.coalesce(func.sum(ChunkRow.word_count), 0))
            .join(ChunkRow, ChunkRow.video_id == VideoRow.id, isouter=True)
            .group_by(VideoRow.id)
            .order_by(VideoRow.indexed_at.desc(), VideoRow.id)
        )
        with Session(self.engine) as session:
            rows = session.execute(statement).all()
        return [
            VideoSummary(v.id, v.title, v.channel, v.upload_date, v.source, v.language, chunks, int(words))
            for v, chunks, words in rows
        ]

    def delete(self, video_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(VideoRow).where(VideoRow.id == video_id))

    def video_ids(self) -> set[str]:
        with Session(self.engine) as session:
            return set(session.scalars(select(VideoRow.id)))
