import json
import shutil
import tempfile
from pathlib import Path

from kalam.adapters.process import Finished, ToolTimeoutError, run_tool
from kalam.domain.captions import LIVE_CHAT
from kalam.domain.links import youtube_link
from kalam.domain.models import Cue, ListedVideo, Listing, TrackChoice, VideoInfo
from kalam.domain.parse import parse_json3, parse_vtt
from kalam.ports.media import MediaError, OnPercent

CAPTION_FORMATS = ("json3", "vtt", "srt")
SUB_FORMAT_PREFERENCE = "/".join(CAPTION_FORMATS) + "/best"
DEFAULT_SLEEP_SECONDS = 2
# Default clients get the bot check from IPv4-only networks (e.g. Docker Desktop); mweb still answers.
PLAYER_CLIENTS = "youtube:player_client=default,mweb"
PROGRESS_PREFIX = "kalam-progress"
PROGRESS_TEMPLATE = (
    f"download:{PROGRESS_PREFIX} "
    "%(progress.downloaded_bytes)s %(progress.total_bytes)s %(progress.total_bytes_estimate)s"
)
PROGRESS_SECONDS = 2
LOOKUP_TIMEOUT_SECONDS = 15 * 60
DOWNLOAD_TIMEOUT_SECONDS = 2 * 60 * 60
LISTING_TEMPLATE = "%(.{id,title,duration,view_count,playlist_title,playlist_channel,playlist_uploader,playlist_uploader_id})j"


class YtDlpError(MediaError):
    pass


def binary() -> str:
    found = shutil.which("yt-dlp")
    if found is None:
        raise YtDlpError("yt-dlp not found: reinstall kalam, it comes with it")
    return found


def command(args: list[str]) -> list[str]:
    return [
        binary(),
        "--ignore-config",
        "--no-update",
        "--ignore-errors",
        "--extractor-args",
        PLAYER_CLIENTS,
        *args,
    ]


def run(args: list[str]) -> Finished:
    try:
        return run_tool(command(args), LOOKUP_TIMEOUT_SECONDS)
    except ToolTimeoutError as error:
        raise YtDlpError(str(error)) from error


def number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def parse_percent(line: str) -> int | None:
    prefix, _, rest = line.partition(" ")
    fields = [number(part) for part in rest.split()]
    if prefix != PROGRESS_PREFIX or len(fields) != 3:
        return None
    downloaded, total, estimate = fields
    size = total or estimate
    if downloaded is None or not size:
        return None
    return min(100, int(downloaded * 100 / size))


def run_with_progress(args: list[str], on_percent: OnPercent) -> str:
    progress = [
        "--newline",
        "--progress-delta",
        str(PROGRESS_SECONDS),
        "--progress-template",
        PROGRESS_TEMPLATE,
    ]
    output: list[str] = []
    last: int | None = None

    def on_line(line: str) -> None:
        nonlocal last
        percent = parse_percent(line)
        if percent is None:
            output.append(line)
        elif percent != last:
            last = percent
            on_percent(percent)

    try:
        run_tool(command([*progress, *args]), DOWNLOAD_TIMEOUT_SECONDS, on_line)
    except ToolTimeoutError as error:
        raise YtDlpError(str(error)) from error
    return "".join(output)


def last_error(stderr: str) -> str:
    errors = [line for line in stderr.splitlines() if line.startswith("ERROR")]
    return (errors or stderr.splitlines() or ["yt-dlp returned nothing"])[-1].strip()


def parse_info(raw: dict, path: Path) -> VideoInfo:
    manual = tuple(code for code in (raw.get("subtitles") or {}) if code != LIVE_CHAT)
    auto = tuple(code for code in (raw.get("automatic_captions") or {}) if code != LIVE_CHAT)
    return VideoInfo(
        id=raw["id"],
        title=raw.get("title") or raw["id"],
        url=raw.get("webpage_url") or f"https://www.youtube.com/watch?v={raw['id']}",
        channel=raw.get("channel") or "",
        upload_date=raw.get("upload_date") or "",
        language=raw.get("language"),
        manual_langs=manual,
        auto_langs=auto,
        info_json_path=str(path),
    )


class YtDlpMedia:
    def __init__(self, work_dir: Path, sleep_seconds: int = DEFAULT_SLEEP_SECONDS) -> None:
        self.work_dir = work_dir
        self.sleep_seconds = sleep_seconds

    def listing(self, url: str) -> Listing:
        result = run(
            ["--flat-playlist", "--skip-download", "--print", LISTING_TEMPLATE, "--", youtube_link(url)]
        )
        rows = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
        videos = {row["id"]: row for row in rows if row.get("id")}
        if not videos:
            raise YtDlpError(f"no videos found for {url}: {last_error(result.stderr)}")
        first = rows[0]
        return Listing(
            url=url,
            title=first.get("playlist_title") or "",
            channel=first.get("playlist_channel") or first.get("playlist_uploader") or "",
            handle=first.get("playlist_uploader_id") or "",
            videos=tuple(
                ListedVideo(
                    row["id"], row.get("title") or row["id"], row.get("duration"), row.get("view_count")
                )
                for row in videos.values()
            ),
        )

    def videos(self, url: str) -> list[VideoInfo]:
        target = Path(tempfile.mkdtemp(prefix="info-", dir=self._ensure(self.work_dir)))
        result = run(
            [
                "--skip-download",
                "--write-info-json",
                "--no-clean-info-json",
                "-o",
                "%(id)s.%(ext)s",
                "-P",
                str(target),
                "--sleep-requests",
                str(self.sleep_seconds),
                "--",
                youtube_link(url),
            ]
        )
        paths = sorted(target.glob("*.info.json"), key=lambda path: path.stat().st_mtime_ns)
        if not paths:
            raise YtDlpError(f"no videos found for {url}: {last_error(result.stderr)}")
        raws = [(json.loads(path.read_text(encoding="utf-8")), path) for path in paths]
        return [parse_info(raw, path) for raw, path in raws if raw.get("_type") != "playlist"]

    def captions(self, video: VideoInfo, choice: TrackChoice) -> list[Cue]:
        target = self._ensure(self.work_dir / "subs")
        run(
            [
                "--load-info-json",
                video.info_json_path,
                "--skip-download",
                "--write-subs",
                "--write-auto-subs",
                "--sub-langs",
                choice.lang,
                "--sub-format",
                SUB_FORMAT_PREFERENCE,
                "-o",
                "%(id)s.%(ext)s",
                "-P",
                str(target),
                "--sleep-subtitles",
                str(self.sleep_seconds),
            ]
        )
        for suffix in CAPTION_FORMATS:
            path = target / f"{video.id}.{choice.lang}.{suffix}"
            if path.exists():
                raw = path.read_text(encoding="utf-8", errors="replace")
                return parse_json3(raw) if suffix == "json3" else parse_vtt(raw)
        return []

    def audio(self, video: VideoInfo, on_percent: OnPercent) -> Path:
        target = self._ensure(self.work_dir / "audio") / f"{video.id}.mp3"
        if not target.exists():
            output = run_with_progress(
                ["-x", "--audio-format", "mp3", "-o", str(target.with_suffix(".%(ext)s")), "--", video.url],
                on_percent,
            )
            if not target.exists():
                raise YtDlpError(f"audio download failed for {video.id}: {last_error(output)}")
        return target

    @staticmethod
    def _ensure(path: Path) -> Path:
        if path.is_symlink() and not path.exists():
            raise YtDlpError(f"{path} is a broken symlink to {path.readlink()}; remove it or fix its target")
        path.mkdir(parents=True, exist_ok=True)
        return path
