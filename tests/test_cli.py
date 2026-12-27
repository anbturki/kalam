from kalam import main
from kalam.adapters.json_store import JsonTranscriptStore
from kalam.application.indexing import index_all
from kalam.domain.models import Chunk, Cue, Transcript, TranscriptSource
from kalam.ports.index import IndexStats


class FakeIndex:
    def __init__(self):
        self.replaced = []

    def replace(self, transcript, chunks: list[Chunk]):
        self.replaced.append((transcript.video_id, len(chunks)))

    def video_ids(self):
        return set()

    def stats(self):
        return IndexStats(0, 0, 0)

    def sample(self, count, seed, min_words):
        return []

    def all_chunks(self):
        return []

    def keyword_ranking(self, query_key, limit):
        return []


def test_index_all_chunks_every_stored_transcript(tmp_path):
    store = JsonTranscriptStore(tmp_path)
    cues = (Cue(0, 10, " ".join(["كلمة"] * 20)),)
    for video_id in ("a", "b"):
        store.save(Transcript(video_id, "t", "u", "c", "2026", "ar", TranscriptSource.MANUAL, cues))
    index = FakeIndex()
    assert index_all(store, index) == 2
    assert index.replaced == [("a", 1), ("b", 1)]


def test_unknown_command_is_rejected(tmp_path):
    try:
        main(["--data-dir", str(tmp_path), "nope"])
    except SystemExit as exit_:
        assert exit_.code == 2


def test_every_command_that_embeds_accepts_a_model_and_dim():
    from kalam.cli import build_parser

    for command in (["embed", "--model", "bge-m3"], ["sync", "u"], ["import", "f.srt"]):
        args = build_parser().parse_args(command)
        assert hasattr(args, "model") and hasattr(args, "dim"), command
