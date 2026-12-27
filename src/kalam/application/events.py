from collections.abc import Callable
from enum import StrEnum


class EventKind(StrEnum):
    RESUMED = "resumed"
    LISTING = "listing"
    LISTED = "listed"
    FETCHING = "fetching"
    VIDEO = "video"
    PASSAGE = "passage"
    STATS = "stats"
    INDEXING = "indexing"
    INDEXED = "indexed"
    EMBEDDING = "embedding"
    EMBEDDED = "embedded"
    SCORES = "scores"
    LIBRARY_VIDEO = "library_video"
    PHRASE = "phrase"
    COVERAGE = "coverage"
    TERM = "term"
    RUN = "run"
    STEP = "step"
    TOOL = "tool"
    RESULT = "result"
    CHECK = "check"
    ERROR = "error"


Emit = Callable[[EventKind, dict[str, object]], None]
