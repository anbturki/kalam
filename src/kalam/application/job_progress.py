from collections.abc import Iterable, Mapping

from kalam.application.events import EventKind


class ProgressTally:
    """Counts each video once across the whole job, so a resumed job keeps the progress it already made."""

    def __init__(self, earlier: Iterable[Mapping[str, object]] = ()) -> None:
        self.totals: dict[str, int] = {}
        self.done: set[str] = set()
        self.unnamed = 0
        for event in earlier:
            self.add(event)

    def add(self, event: Mapping[str, object]) -> None:
        kind = event.get("event")
        if kind == EventKind.LISTED:
            count = event.get("count")
            stored = event.get("stored")
            self.totals[str(event.get("url", len(self.totals)))] = count if isinstance(count, int) else 0
            if isinstance(stored, list):
                self.done.update(str(video) for video in stored)
        if kind == EventKind.VIDEO:
            video = event.get("video_id")
            if video is None:
                self.unnamed += 1
            else:
                self.done.add(str(video))

    def progress(self) -> dict[str, int]:
        return {"done": len(self.done) + self.unnamed, "total": sum(self.totals.values())}
