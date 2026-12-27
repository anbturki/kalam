from kalam.domain.models import CorpusScope
from kalam.domain.pace import Pace, pace_of
from kalam.ports.pace import PaceSource

DEFAULT_VIDEOS = 20


def pace_report(
    source: PaceSource, scope: CorpusScope, video_limit: int = DEFAULT_VIDEOS
) -> dict[str, object]:
    per_video: list[tuple[str, str, str, str, Pace]] = []
    per_channel: dict[str, Pace] = {}
    for row in source.rows(scope):
        pace = pace_of(row.cues)
        per_video.append((row.video_id, row.title, row.channel, row.source, pace))
        per_channel[row.channel] = per_channel.get(row.channel, Pace()).plus(pace)
    per_video.sort(key=lambda item: -item[4].words)
    return {
        "channels": [
            {"channel": channel, "videos": sum(1 for v in per_video if v[2] == channel), **pace_fields(pace)}
            for channel, pace in sorted(per_channel.items(), key=lambda item: -item[1].words)
        ],
        "videos": [
            {
                "video_id": video_id,
                "title": title,
                "channel": channel,
                "source": source_name,
                **pace_fields(pace),
            }
            for video_id, title, channel, source_name, pace in per_video[:video_limit]
        ],
    }


def pace_fields(pace: Pace) -> dict[str, object]:
    return {
        "words": pace.words,
        "words_per_minute": pace.words_per_minute,
        "words_per_minute_overall": pace.words_per_minute_overall,
        "pauses": pace.pauses,
        "average_pause_seconds": pace.average_pause,
    }
