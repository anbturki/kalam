from kalam.domain.models import TrackChoice, TranscriptSource, VideoInfo

LIVE_CHAT = "live_chat"
ORIGINAL_SUFFIX = "-orig"


def base_language(code: str) -> str:
    return code.split("-", 1)[0].lower()


def spoken_language(video: VideoInfo) -> str | None:
    if video.language:
        return base_language(video.language)
    originals = sorted(code for code in video.auto_langs if code.endswith(ORIGINAL_SUFFIX))
    if originals:
        return base_language(originals[0])
    return None


def choose_track(video: VideoInfo) -> TrackChoice | None:
    """Pick the best caption in the spoken language, or None when only translations exist."""
    spoken = spoken_language(video)
    if spoken is None:
        return None

    manual = sorted(code for code in video.manual_langs if code != LIVE_CHAT)
    in_spoken = [code for code in manual if base_language(code) == spoken]
    if in_spoken:
        return TrackChoice(in_spoken[0], TranscriptSource.MANUAL)

    auto = set(video.auto_langs) - {LIVE_CHAT}
    for code in (f"{spoken}{ORIGINAL_SUFFIX}", spoken):
        if code in auto:
            return TrackChoice(code, TranscriptSource.AUTO)
    return None
