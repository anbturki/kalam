from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from kalam.domain.models import Cue, Listing, TrackChoice, VideoInfo

OnPercent = Callable[[int], None]


class MediaError(RuntimeError):
    pass


class MediaSource(Protocol):
    def listing(self, url: str) -> Listing: ...

    def videos(self, url: str) -> list[VideoInfo]: ...

    def captions(self, video: VideoInfo, choice: TrackChoice) -> list[Cue]: ...

    def audio(self, video: VideoInfo, on_percent: OnPercent) -> Path: ...
