from typing import Protocol

import numpy as np

from kalam.domain.models import StoredChunk


class VectorStore(Protocol):
    def pending(self, model: str) -> list[StoredChunk]: ...

    def embedded_count(self, model: str) -> int: ...

    def save(self, model: str, chunk_ids: list[int], vectors: np.ndarray) -> None: ...

    def nearest(self, model: str, query: np.ndarray, limit: int) -> list[int]: ...

    def neighbors(self, model: str, chunk_id: int, limit: int) -> list[int]: ...
