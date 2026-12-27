from kalam.domain.job_live import JobActivity, live_of


def test_rate_and_eta_come_from_the_median_gap_between_recent_finishes():
    activity = JobActivity(
        last_event_at=105.0,
        fetching={"event": "fetching", "stage": "audio", "percent": 40, "index": 12, "total": 100},
        finish_times=[0.0, 10.0, 20.0, 30.0, 1000.0],
    )

    live = live_of(activity, done=10, total=110)

    assert (live.stage, live.percent, live.position, live.of) == ("audio", 40, 12, 100)
    assert live.videos_per_minute == 6.0
    assert live.eta_seconds == 1000


def test_too_few_finished_videos_gives_no_estimate():
    live = live_of(JobActivity(finish_times=[1.0, 2.0]), done=1, total=10)

    assert (live.videos_per_minute, live.eta_seconds) == (None, None)


def test_a_job_with_no_activity_has_an_empty_live_state():
    live = live_of(JobActivity(), done=0, total=0)

    assert live.stage is None and live.last_event_at is None
