import json
import shutil
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from kalam import config
from kalam.setup.envfile import PRIVATE_DIR, PRIVATE_FILE, replace_file

COMPOSE_NAME = "compose.yaml"
CONTENT_NAME = "content"
DATA_NAME = "data"
OWN_NAMES = (config.SETTINGS_NAME, COMPOSE_NAME, CONTENT_NAME, DATA_NAME, config.MARKER_NAME)
KEPT_IN_A_CLONE = (COMPOSE_NAME, CONTENT_NAME, DATA_NAME)
IGNORED_NAMES = (".DS_Store",)


class HomeError(config.ConfigError):
    pass


@dataclass(frozen=True)
class Marker:
    id: str
    path: str


def read_marker(home: Path) -> Marker | None:
    file = home / config.MARKER_NAME
    if not file.is_file() or file.is_symlink():
        return None
    try:
        saved = json.loads(file.read_text(encoding="utf-8"))
        return Marker(str(uuid.UUID(saved["id"])), str(saved["path"]))
    except (ValueError, KeyError, TypeError):
        raise HomeError(f"{file} is damaged: restore it, or choose another folder") from None


def write_marker(home: Path, marker: Marker) -> None:
    replace_file(home / config.MARKER_NAME, json.dumps(asdict(marker)) + "\n", PRIVATE_FILE)


def refuse_links(home: Path) -> None:
    chosen = config.chosen_home()
    links = [path for path in (chosen, *(home / name for name in OWN_NAMES)) if path.is_symlink()]
    if links:
        raise HomeError(f"{links[0]} is a symbolic link: Kalam only writes to real files and folders")


def refuse_copy(home: Path, marker: Marker) -> None:
    """A copied folder would share the Docker volumes of the first one, and could delete them."""
    first = Path(marker.path)
    if first == home:
        return
    original = read_marker(first) if first.is_dir() else None
    if original and original.id == marker.id and not first.samefile(home):
        raise HomeError(
            f"{home} is a copy of {first}: run kalam setup with {config.HOME_VAR} set to an empty folder"
        )


def check_home(home: Path) -> Marker | None:
    """The marker of a home that Kalam made, or None when a new one can be made there."""
    refuse_links(home)
    if home.exists() and not home.is_dir():
        raise HomeError(f"{home} is a file, not a folder")
    marker = read_marker(home)
    if marker:
        refuse_copy(home, marker)
        return marker
    if config.in_source_checkout() or not home.exists():
        return None
    if any(path.name not in IGNORED_NAMES for path in home.iterdir()):
        raise HomeError(
            f"{home} has files that Kalam did not make: set {config.HOME_VAR} to a new or empty folder"
        )
    return None


def require_home(home: Path) -> Marker:
    marker = check_home(home)
    if marker is None:
        raise HomeError(f"Kalam is not set up in {home}: run kalam setup")
    return marker


def claim_home(home: Path) -> Marker:
    found = check_home(home)
    marker = Marker(found.id if found else str(uuid.uuid4()), str(home))
    if found != marker:
        home.mkdir(mode=PRIVATE_DIR, parents=True, exist_ok=True)
        write_marker(home, marker)
    return marker


def own_paths(home: Path) -> list[Path]:
    kept = KEPT_IN_A_CLONE if config.in_source_checkout() else ()
    return [home / name for name in OWN_NAMES if name not in kept and (home / name).exists()]


def remove_home(home: Path) -> None:
    require_home(home)
    for path in own_paths(home):
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
    if not config.in_source_checkout() and not any(home.iterdir()):
        home.rmdir()
