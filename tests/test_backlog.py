from kalam.application.backlog import compact_backlog


def test_stage_progress_of_finished_videos_is_dropped_but_running_ones_stay():
    events = [
        {"event": "listed", "videos": []},
        {"event": "fetching", "video_id": "a", "stage": "audio", "percent": 10},
        {"event": "fetching", "video_id": "a", "stage": "saving", "percent": None},
        {"event": "video", "video_id": "a", "outcome": "stored"},
        {"event": "fetching", "video_id": "b", "stage": "audio", "percent": 20},
    ]

    kept = compact_backlog(events)

    assert [(e["event"], e.get("video_id")) for e in kept] == [
        ("listed", None),
        ("video", "a"),
        ("fetching", "b"),
    ]


def test_snapshot_cache_reads_only_new_events_after_the_first_call():
    from kalam.application.backlog import SnapshotCache

    recorded = [{"event": "listed"}, {"event": "video", "video_id": "a"}]
    calls: list[int] = []

    def load_after(job_id: str, cursor: int) -> list[dict]:
        calls.append(cursor)
        return recorded[cursor:]

    cache = SnapshotCache()
    first, cursor = cache.snapshot("job", load_after)
    recorded.append({"event": "fetching", "video_id": "b"})
    second, next_cursor = cache.snapshot("job", load_after)

    assert (calls, cursor, next_cursor) == ([0, 2], 2, 3)
    assert len(first) == 2 and len(second) == 3


def test_snapshot_cache_forgets_the_oldest_job_when_full():
    from kalam.application.backlog import SnapshotCache

    cache = SnapshotCache(capacity=1)
    cache.snapshot("a", lambda job, cursor: [{"event": "listed"}])
    cache.snapshot("b", lambda job, cursor: [{"event": "listed"}])
    seen: list[int] = []
    cache.snapshot("a", lambda job, cursor: seen.append(cursor) or [])

    assert seen == [0]
