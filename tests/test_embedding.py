import numpy as np

from kalam.application.embedding import SAVE_EVERY, embed_pending
from kalam.domain.models import StoredChunk


class FakeVectors:
    def __init__(self, chunks: list[StoredChunk]) -> None:
        self.chunks = chunks
        self.saved: dict[int, np.ndarray] = {}

    def pending(self, model: str) -> list[StoredChunk]:
        return [chunk for chunk in self.chunks if chunk.id not in self.saved]

    def save(self, model: str, chunk_ids: list[int], vectors: np.ndarray) -> None:
        self.saved.update(zip(chunk_ids, vectors))

    def nearest(self, model: str, query: np.ndarray, limit: int) -> list[int]:
        return []


class FakeEmbedder:
    tag = "fake"

    def __init__(self) -> None:
        self.calls: list[list[str]] = []

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        self.calls.append(texts)
        return np.ones((len(texts), 4), dtype=np.float32)

    def embed_queries(self, texts: list[str]) -> np.ndarray:
        return np.ones((len(texts), 4), dtype=np.float32)


def chunk(chunk_id: int) -> StoredChunk:
    return StoredChunk(chunk_id, "v", 0.0, 1.0, f"text {chunk_id}", f"key {chunk_id}")


def test_only_chunks_without_a_vector_are_embedded() -> None:
    vectors = FakeVectors([chunk(1), chunk(2)])
    embedder = FakeEmbedder()
    assert embed_pending(vectors, embedder) == 2
    vectors.chunks.append(chunk(3))
    assert embed_pending(vectors, embedder) == 1
    assert embedder.calls[-1] == ["text 3"]


def test_nothing_pending_makes_no_embedding_call() -> None:
    embedder = FakeEmbedder()
    assert embed_pending(FakeVectors([]), embedder) == 0
    assert embedder.calls == []


def test_large_backlogs_are_saved_in_batches() -> None:
    vectors = FakeVectors([chunk(index) for index in range(SAVE_EVERY + 1)])
    embedder = FakeEmbedder()
    assert embed_pending(vectors, embedder) == SAVE_EVERY + 1
    assert [len(call) for call in embedder.calls] == [SAVE_EVERY, 1]


def test_progress_is_reported_after_each_batch() -> None:
    vectors = FakeVectors([chunk(index) for index in range(SAVE_EVERY + 1)])
    reported: list[tuple[int, int]] = []
    embed_pending(vectors, FakeEmbedder(), lambda done, total: reported.append((done, total)))
    total = SAVE_EVERY + 1
    assert reported == [(0, total), (SAVE_EVERY, total), (total, total)]
