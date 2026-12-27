from enum import StrEnum

from kalam.domain.models import Transcript


class ExportFormat(StrEnum):
    MARKDOWN = "md"
    SRT = "srt"


def clock(seconds: float, separator: str) -> str:
    millis = round(seconds * 1000)
    hours, rest = divmod(millis, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    return f"{hours:02}:{minutes:02}:{rest // 1000:02}{separator}{rest % 1000:03}"


def render_markdown(transcript: Transcript) -> str:
    lines = [f"# {transcript.title}", ""]
    if transcript.url:
        lines += [transcript.url, ""]
    for cue in transcript.cues:
        lines.append(f"[{clock(cue.start, '.')[:8]}] {cue.text}")
    return "\n".join(lines) + "\n"


def render_srt(transcript: Transcript) -> str:
    blocks = [
        f"{number}\n{clock(cue.start, ',')} --> {clock(cue.end, ',')}\n{cue.text}\n"
        for number, cue in enumerate(transcript.cues, start=1)
    ]
    return "\n".join(blocks)


RENDERERS = {ExportFormat.MARKDOWN: render_markdown, ExportFormat.SRT: render_srt}


def export(transcript: Transcript, fmt: ExportFormat) -> str:
    return RENDERERS[fmt](transcript)
