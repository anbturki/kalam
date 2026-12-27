from dataclasses import dataclass, field
from statistics import median

MIN_SAMPLES = 3
SECONDS_PER_MINUTE = 60


@dataclass(frozen=True)
class JobActivity:
    last_event_at: float | None = None
    fetching: dict[str, object] | None = None
    finish_times: list[float] = field(default_factory=list)


@dataclass(frozen=True)
class JobLive:
    stage: str | None = None
    percent: int | None = None
    position: int | None = None
    of: int | None = None
    videos_per_minute: float | None = None
    eta_seconds: int | None = None
    last_event_at: float | None = None


def _int(value: object) -> int | None:
    return value if isinstance(value, int) else None


def live_of(activity: JobActivity, done: int, total: int) -> JobLive:
    fetching = activity.fetching or {}
    stage = fetching.get("stage")
    times = sorted(activity.finish_times)
    per_video = (
        median(later - earlier for earlier, later in zip(times, times[1:], strict=False))
        if len(times) >= MIN_SAMPLES
        else 0
    )
    rate = round(SECONDS_PER_MINUTE / per_video, 1) if per_video > 0 else None
    eta = round(per_video * (total - done)) if per_video > 0 and total > done else None
    return JobLive(
        stage=stage if isinstance(stage, str) else None,
        percent=_int(fetching.get("percent")),
        position=_int(fetching.get("index")),
        of=_int(fetching.get("total")),
        videos_per_minute=rate,
        eta_seconds=eta,
        last_event_at=activity.last_event_at,
    )
