import tempfile
import uuid
from pathlib import Path

from kalam.adapters.whisper_workers_ai import split_audio
from kalam.config import r2_prefix
from kalam.application.own_files import own_video_id
from kalam.domain.models import Collection
from kalam.ports.audio import AudioStore


def windows_request(
    path: Path, language: str, title: str | None, audio: AudioStore
) -> tuple[str, dict[str, object]]:
    video_id = own_video_id(path)
    name = title or path.stem
    prefix = r2_prefix()
    run = uuid.uuid4().hex
    keys: list[str] = []
    with tempfile.TemporaryDirectory() as workdir:
        for part in split_audio(path, Path(workdir)):
            key = f"{prefix}/{run}/{part.name}"
            audio.put(key, part)
            keys.append(key)
    request: dict[str, object] = {
        "video_id": video_id,
        "title": name,
        "url": "",
        "channel": "",
        "upload_date": "",
        "language": language,
        "collection": Collection.OWN.value,
        "keys": keys,
    }
    return name, request
