from collections.abc import Callable

from kalam.application.progress import OnProgress, ignore_progress
from kalam.domain.chunk import chunk_transcript
from kalam.domain.models import Transcript
from kalam.ports.index import ChunkIndex
from kalam.ports.store import TranscriptStore


OnIndexed = Callable[[Transcript], None]


def ignore_indexed(transcript: Transcript) -> None:
    return None


def index_all(
    store: TranscriptStore,
    index: ChunkIndex,
    force: bool = False,
    on_progress: OnProgress = ignore_progress,
    on_indexed: OnIndexed = ignore_indexed,
) -> int:
    stored = store.ids()
    pending = stored if force else sorted(set(stored) - index.video_ids())
    on_progress(0, len(pending))
    for done, video_id in enumerate(pending, start=1):
        transcript = store.load(video_id)
        index.replace(transcript, chunk_transcript(transcript))
        on_indexed(transcript)
        on_progress(done, len(pending))
    return len(pending)
