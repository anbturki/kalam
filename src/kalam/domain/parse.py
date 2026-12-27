import json
import re

from kalam.domain.models import Cue

TIMESTAMP_LINE = re.compile(
    r"^(?P<start>\d{1,2}:\d{2}:\d{2}[.,]\d{3}|\d{1,2}:\d{2}[.,]\d{3})\s+-->\s+"
    r"(?P<end>\d{1,2}:\d{2}:\d{2}[.,]\d{3}|\d{1,2}:\d{2}[.,]\d{3})"
)
INLINE_TAGS = re.compile(r"</?[a-zA-Z][^>]*>|<\d{1,2}:\d{2}:\d{2}[.,]\d{3}>")
MS_PER_SECOND = 1000
SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3600


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_json3(raw: str) -> list[Cue]:
    cues: list[Cue] = []
    for event in json.loads(raw).get("events") or []:
        segments = event.get("segs")
        if not segments:
            continue
        text = "".join(segment.get("utf8", "") for segment in segments)
        start = float(event.get("tStartMs", 0)) / MS_PER_SECOND
        end = start + float(event.get("dDurationMs", 0)) / MS_PER_SECOND
        if event.get("aAppend") and cues:
            if not text.strip():
                continue
            previous = cues[-1]
            cues[-1] = Cue(previous.start, max(previous.end, end), collapse(f"{previous.text} {text}"))
            continue
        text = collapse(text)
        if text:
            cues.append(Cue(start, end, text))
    return cues


def parse_timecode(value: str) -> float:
    parts = value.replace(",", ".").split(":")
    seconds = float(parts[-1])
    if len(parts) > 1:
        seconds += int(parts[-2]) * SECONDS_PER_MINUTE
    if len(parts) > 2:
        seconds += int(parts[-3]) * SECONDS_PER_HOUR
    return seconds


def parse_vtt(raw: str) -> list[Cue]:
    """Parse WebVTT or SRT, dropping the rolling repeats YouTube auto captions carry."""
    cues: list[Cue] = []
    previous_lines: list[str] = []
    block_lines: list[str] = []
    start = end = 0.0
    inside_block = False

    def flush() -> None:
        nonlocal block_lines, previous_lines
        lines = [collapse(INLINE_TAGS.sub("", line)) for line in block_lines]
        lines = [line for line in lines if line]
        fresh = [line for line in lines if line not in previous_lines]
        previous_lines = lines
        block_lines = []
        text = collapse(" ".join(fresh))
        if text:
            cues.append(Cue(start, end, text))

    for line in raw.splitlines():
        match = TIMESTAMP_LINE.match(line.strip())
        if match:
            if inside_block:
                flush()
            start = parse_timecode(match.group("start"))
            end = parse_timecode(match.group("end"))
            inside_block = True
        elif inside_block and line.strip():
            block_lines.append(line.strip())
        elif inside_block:
            flush()
            inside_block = False
    if inside_block:
        flush()
    return cues
