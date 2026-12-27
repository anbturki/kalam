from pathlib import Path
from typing import Protocol


class AudioStore(Protocol):
    def put(self, key: str, path: Path) -> None: ...
