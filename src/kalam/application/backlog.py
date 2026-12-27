import threading
from collections import OrderedDict
from collections.abc import Callable

from kalam.application.events import EventKind


def compact_backlog(events: list[dict[str, object]]) -> list[dict[str, object]]:
    """Drop per-stage progress of videos that already have a final result; the result says it all."""
    done = {event.get("video_id") for event in events if event.get("event") == EventKind.VIDEO.value}
    return [
        event
        for event in events
        if not (event.get("event") == EventKind.FETCHING.value and event.get("video_id") in done)
    ]


class SnapshotCache:
    """Keeps each job's recorded events in memory so opening a job reads only what is new from the database."""

    def __init__(self, capacity: int = 8) -> None:
        self.capacity = capacity
        self.recorded: OrderedDict[str, list[dict[str, object]]] = OrderedDict()
        self.lock = threading.Lock()

    def snapshot(
        self, job_id: str, load_after: Callable[[str, int], list[dict[str, object]]]
    ) -> tuple[list[dict[str, object]], int]:
        with self.lock:
            events = self.recorded.pop(job_id, [])
            events = events + load_after(job_id, len(events))
            self.recorded[job_id] = events
            while len(self.recorded) > self.capacity:
                self.recorded.popitem(last=False)
            return compact_backlog(events), len(events)
