import numpy as np
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import EMBEDDING_DIM, ChunkEmbeddingRow, ChunkRow
from kalam.domain.models import StoredChunk

INSERT_BATCH = 500


class EmbeddingDimensionError(ValueError):
    pass


class PostgresVectorStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def pending(self, model: str) -> list[StoredChunk]:
        done = select(ChunkEmbeddingRow.chunk_id).where(ChunkEmbeddingRow.model == model)
        query = select(ChunkRow).where(ChunkRow.id.not_in(done)).order_by(ChunkRow.id)
        with Session(self.engine) as session:
            rows = session.scalars(query).all()
        return [StoredChunk(r.id, r.video_id, r.start_s, r.end_s, r.text, r.key) for r in rows]

    def embedded_count(self, model: str) -> int:
        statement = (
            select(func.count()).select_from(ChunkEmbeddingRow).where(ChunkEmbeddingRow.model == model)
        )
        with Session(self.engine) as session:
            return session.scalar(statement) or 0

    def save(self, model: str, chunk_ids: list[int], vectors: np.ndarray) -> None:
        if vectors.shape[1] != EMBEDDING_DIM:
            raise EmbeddingDimensionError(
                f"{model} gave {vectors.shape[1]} dims, table holds {EMBEDDING_DIM}"
            )
        with Session(self.engine) as session, session.begin():
            for start in range(0, len(chunk_ids), INSERT_BATCH):
                ids = chunk_ids[start : start + INSERT_BATCH]
                batch = [
                    {"chunk_id": chunk_id, "model": model, "embedding": vector.tolist()}
                    for chunk_id, vector in zip(ids, vectors[start : start + INSERT_BATCH])
                ]
                statement = insert(ChunkEmbeddingRow).values(batch)
                session.execute(
                    statement.on_conflict_do_update(
                        index_elements=["chunk_id", "model"], set_={"embedding": statement.excluded.embedding}
                    )
                )

    def nearest(self, model: str, query: np.ndarray, limit: int) -> list[int]:
        distance = ChunkEmbeddingRow.embedding.cosine_distance(query.tolist())
        statement = (
            select(ChunkEmbeddingRow.chunk_id)
            .where(ChunkEmbeddingRow.model == model)
            .order_by(distance)
            .limit(limit)
        )
        with Session(self.engine) as session:
            return list(session.scalars(statement))

    def neighbors(self, model: str, chunk_id: int, limit: int) -> list[int]:
        with Session(self.engine) as session:
            anchor = session.scalar(
                select(ChunkEmbeddingRow.embedding).where(
                    ChunkEmbeddingRow.chunk_id == chunk_id, ChunkEmbeddingRow.model == model
                )
            )
            if anchor is None:
                return []
            statement = (
                select(ChunkEmbeddingRow.chunk_id)
                .where(ChunkEmbeddingRow.model == model, ChunkEmbeddingRow.chunk_id != chunk_id)
                .order_by(ChunkEmbeddingRow.embedding.cosine_distance(anchor))
                .limit(limit)
            )
            return list(session.scalars(statement))
