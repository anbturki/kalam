import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


class TeleprompterError(ValueError):
    pass


class UnknownScriptError(TeleprompterError):
    pass


class StaleRevisionError(TeleprompterError):
    pass


@dataclass(frozen=True)
class Script:
    slug: str
    title: str
    manifest: dict[str, Any]
    revision: int = 1
    episode_id: str | None = None
    updated_at: datetime | None = None


def check_slug(slug: str) -> str:
    if not SLUG.match(slug):
        raise TeleprompterError(f'bad script name "{slug}": use letters, digits, - and _')
    return slug


def is_card(card: Any) -> bool:
    if not isinstance(card, dict) or not isinstance(card.get("suggestions", []), list):
        return False
    notes = card.get("notes", [])
    return isinstance(notes, list) and all(isinstance(note, dict) for note in notes)


def check_manifest(slug: str, manifest: Any) -> dict[str, Any]:
    if not isinstance(manifest, dict):
        raise TeleprompterError("the manifest must be an object")
    if manifest.get("slug") != slug:
        raise TeleprompterError(f'the manifest is for "{manifest.get("slug")}", not "{slug}"')
    if not isinstance(manifest.get("title"), str):
        raise TeleprompterError("the manifest needs a title")
    cards = manifest.get("cards")
    if not isinstance(cards, list) or not cards:
        raise TeleprompterError("the manifest needs at least one card")
    if not all(is_card(card) for card in cards):
        raise TeleprompterError("every card must be an object, with lists of notes and suggestions")
    return manifest


def first_manifest(slug: str, title: str, lines: list[str]) -> dict[str, Any]:
    cards = [{"scene": 1, "label": str(number), "text": line} for number, line in enumerate(lines, start=1)]
    return {"slug": slug, "title": title, "cards": cards}


def live_cards(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [card for card in manifest.get("cards", []) if "deletedAt" not in card]


def counts(manifest: dict[str, Any]) -> dict[str, int]:
    cards = live_cards(manifest)
    open_notes = sum(1 for card in cards for note in card.get("notes", []) if "resolvedAt" not in note)
    suggested = sum(len(card.get("suggestions", [])) for card in cards)
    return {"cards": len(cards), "open": open_notes, "suggested": suggested}
