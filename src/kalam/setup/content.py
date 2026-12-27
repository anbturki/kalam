import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from kalam.config import RESOURCES

EMPTY_LISTS = ("data/glossary.json", "data/spelling.json")
NEEDED = ("prompts/rules.md", "prompts/examples.md")
SAMPLES = RESOURCES / "samples"
READABLE_DIR = 0o755
READABLE_FILE = 0o644


@dataclass(frozen=True)
class SampleTalk:
    path: Path
    title: str
    language: str


def sample_talks() -> list[SampleTalk]:
    listed = json.loads((SAMPLES / "talks.json").read_text(encoding="utf-8"))
    return [SampleTalk(SAMPLES / entry["file"], entry["title"], entry["language"]) for entry in listed]


def make_folders(target: Path, inside: Path) -> bool:
    """Only new folders become readable for the containers; a linked folder is somebody else's and is left out."""
    if not target.exists():
        target.mkdir(parents=True)
        target.chmod(READABLE_DIR)
    folder = target
    for part in inside.parts:
        folder = folder / part
        if folder.is_symlink():
            return False
        if not folder.exists():
            folder.mkdir()
            folder.chmod(READABLE_DIR)
    return True


def install_content(target: Path, with_samples: bool) -> None:
    """Fills in what is missing and never touches a file that is already there."""
    target = target.resolve()
    source = RESOURCES / "content"
    for path in sorted(source.rglob("*")):
        name = path.relative_to(source)
        wanted = with_samples or name.as_posix() in NEEDED + EMPTY_LISTS
        if path.is_dir() or not wanted or os.path.lexists(target / name):
            continue
        if not make_folders(target, name.parent):
            continue
        if not with_samples and name.as_posix() in EMPTY_LISTS:
            (target / name).write_text("[]\n", encoding="utf-8")
        else:
            shutil.copyfile(path, target / name)
        (target / name).chmod(READABLE_FILE)
