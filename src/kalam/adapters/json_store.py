import json
from dataclasses import asdict
from pathlib import Path

from kalam.domain.models import Collection, Cue, Transcript, TranscriptSource
from kalam.ports.index import VideoSummary


class JsonTranscriptStore:
    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

    def has(self, video_id: str) -> bool:
        return self._path(video_id).exists()

    def save(self, transcript: Transcript) -> None:
        payload = asdict(transcript)
        payload["source"] = transcript.source.value
        payload["collection"] = transcript.collection.value
        self._path(transcript.video_id).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def load(self, video_id: str) -> Transcript:
        raw = json.loads(self._path(video_id).read_text(encoding="utf-8"))
        cues = tuple(Cue(**cue) for cue in raw.pop("cues"))
        collection = Collection(raw.pop("collection", Collection.REFERENCE.value))
        return Transcript(
            **{**raw, "source": TranscriptSource(raw["source"])}, cues=cues, collection=collection
        )

    def delete(self, video_id: str) -> None:
        self._path(video_id).unlink(missing_ok=True)

    def ids(self) -> list[str]:
        return sorted(path.stem for path in self.root.glob("*.json"))

    def stored_among(self, video_ids: list[str]) -> set[str]:
        return set(video_ids) & set(self.ids())

    def summaries(self) -> list[VideoSummary]:
        transcripts = (self.load(video_id) for video_id in self.ids())
        return [
            VideoSummary(t.video_id, t.title, t.channel, t.upload_date, t.source.value, t.language, 0, 0)
            for t in transcripts
        ]

    def _path(self, video_id: str) -> Path:
        return self.root / f"{video_id}.json"
