from dataclasses import dataclass
from typing import Protocol

from kalam.domain.models import Chunk, CorpusScope, StoredChunk, Transcript


@dataclass(frozen=True)
class IndexStats:
    videos: int
    chunks: int
    words: int


@dataclass(frozen=True)
class VideoSummary:
    id: str
    title: str
    channel: str
    upload_date: str
    source: str
    language: str
    chunks: int
    words: int


class ChunkIndex(Protocol):
    def replace(self, transcript: Transcript, chunks: list[Chunk]) -> None: ...

    def stats(self) -> IndexStats: ...

    def sample(self, count: int, seed: str, min_words: int) -> list[Chunk]: ...

    def all_chunks(self) -> list[StoredChunk]: ...

    def keyword_ranking(self, query_key: str, limit: int) -> list[int]: ...

    def chunks_by_id(self, ids: list[int]) -> list[StoredChunk]: ...

    def video_titles(self, video_ids: list[str]) -> dict[str, str]: ...

    def chunk_at(self, video_id: str, second: float) -> StoredChunk | None: ...

    def ids_in_scope(self, ids: list[int], scope: CorpusScope) -> set[int]: ...

    def surrounding(self, video_id: str, start: float, count: int) -> tuple[list[str], list[str]]: ...

    def videos(self) -> list[VideoSummary]: ...

    def delete(self, video_id: str) -> None: ...

    def video_ids(self) -> set[str]: ...
