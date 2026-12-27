import base64
import shutil
import tempfile
from pathlib import Path

from kalam.adapters.process import ToolTimeoutError, run_tool
from kalam.adapters.workers_ai import API_BASE, Post, cloudflare_post
from kalam.config import ACCOUNT_ID_VAR, required_env
from kalam.domain.models import Cue

MODEL = "@cf/openai/whisper-large-v3-turbo"
WINDOW_SECONDS = 120
SPLIT_TIMEOUT_SECONDS = 60 * 60


class AudioSplitError(RuntimeError):
    pass


def split_audio(audio: Path, target: Path) -> list[Path]:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise AudioSplitError("ffmpeg not found: brew install ffmpeg, or apt install ffmpeg")
    command = [
        ffmpeg, "-v", "error", "-i", str(audio), "-vn", "-ac", "1", "-ar", "16000",
        "-c:a", "libmp3lame", "-b:a", "48k", "-f", "segment",
        "-segment_time", str(WINDOW_SECONDS), str(target / "part-%04d.mp3"),
    ]  # fmt: skip
    try:
        result = run_tool(command, SPLIT_TIMEOUT_SECONDS)
    except ToolTimeoutError as error:
        raise AudioSplitError(str(error)) from error
    if result.returncode != 0:
        raise AudioSplitError(result.stderr.strip()[-200:])
    return sorted(target.glob("part-*.mp3"))


class WorkersAiWhisper:
    def __init__(self, post: Post = cloudflare_post, account_id: str | None = None) -> None:
        self.post = post
        self.account_id = account_id or required_env(ACCOUNT_ID_VAR)

    def transcribe(self, audio: Path, language: str) -> list[Cue]:
        url = f"{API_BASE}/{self.account_id}/ai/run/{MODEL}"
        cues: list[Cue] = []
        offset = 0.0
        with tempfile.TemporaryDirectory() as workdir:
            for part in split_audio(audio, Path(workdir)):
                encoded = base64.b64encode(part.read_bytes()).decode()
                result = self.post(url, {"audio": encoded, "language": language})["result"]
                for segment in result["segments"] or []:
                    text = segment["text"].strip()
                    if text:
                        cues.append(Cue(offset + segment["start"], offset + segment["end"], text))
                offset += result["transcription_info"]["duration"]
        return cues
