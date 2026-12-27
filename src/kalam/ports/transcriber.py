from pathlib import Path
from typing import Protocol

from kalam.domain.models import Cue


class Transcriber(Protocol):
    def transcribe(self, audio: Path, language: str) -> list[Cue]: ...
