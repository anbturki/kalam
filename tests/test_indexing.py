from kalam.application.indexing import index_all
from kalam.domain.models import Cue, Transcript, TranscriptSource


class Store:
    def __init__(self, ids: list[str]) -> None:
        self.items = {
            i: Transcript(i, i, "", "", "", "ar", TranscriptSource.MANUAL, (Cue(0.0, 1.0, "x " * 20),))
            for i in ids
        }

    def ids(self) -> list[str]:
        return sorted(self.items)

    def stored_among(self, video_ids: list[str]) -> set[str]:
        return set(video_ids) & set(self.items)

    def load(self, video_id: str) -> Transcript:
        return self.items[video_id]


class Index:
    def __init__(self, known: set[str]) -> None:
        self.known = known
        self.replaced: list[str] = []

    def video_ids(self) -> set[str]:
        return self.known

    def replace(self, transcript, chunks) -> None:
        self.replaced.append(transcript.video_id)


def test_only_unindexed_videos_are_loaded():
    index = Index({"a"})
    assert index_all(Store(["a", "b", "c"]), index) == 2
    assert index.replaced == ["b", "c"]


def test_force_rechecks_every_video():
    index = Index({"a"})
    assert index_all(Store(["a", "b"]), index, force=True) == 2
    assert index.replaced == ["a", "b"]


def test_progress_counts_each_indexed_video():
    reported = []
    index_all(
        Store(["a", "b", "c"]), Index({"a"}), on_progress=lambda done, total: reported.append((done, total))
    )
    assert reported == [(0, 2), (1, 2), (2, 2)]


def test_on_indexed_is_called_for_each_newly_indexed_transcript():
    from kalam.application.indexing import index_all

    class Store:
        def ids(self):
            return ["a", "b"]

        def load(self, video_id):
            return video_id

    class Index:
        def __init__(self):
            self.replaced = []

        def video_ids(self):
            return {"a"}

        def replace(self, transcript, chunks):
            self.replaced.append(transcript)

    import kalam.application.indexing as module

    seen = []
    original = module.chunk_transcript
    module.chunk_transcript = lambda transcript: []
    try:
        count = index_all(Store(), Index(), on_indexed=seen.append)
    finally:
        module.chunk_transcript = original

    assert (count, seen) == (1, ["b"])
