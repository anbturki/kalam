from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from kalam.domain.teleprompter import Script, StaleRevisionError, TeleprompterError, UnknownScriptError


class MemoryScriptStore:
    def __init__(self) -> None:
        self.saved: dict[str, Script] = {}

    def scripts(self) -> list[Script]:
        return sorted(self.saved.values(), key=lambda script: script.updated_at or datetime.min, reverse=True)

    def script(self, slug: str) -> Script | None:
        return self.saved.get(slug)

    def by_episode(self, episode_id: str) -> Script | None:
        return next((script for script in self.saved.values() if script.episode_id == episode_id), None)

    def create(self, script: Script) -> Script:
        if script.slug in self.saved:
            raise TeleprompterError(f"script {script.slug} already exists")
        self.saved[script.slug] = replace(script, revision=1, updated_at=datetime.now(UTC))
        return self.saved[script.slug]

    def save(self, slug: str, manifest: dict[str, Any], revision: int) -> Script:
        current = self.saved.get(slug)
        if current is None:
            raise UnknownScriptError(slug)
        if current.revision != revision:
            raise StaleRevisionError(f"script {slug} changed since revision {revision}")
        self.saved[slug] = replace(
            current,
            manifest=manifest,
            title=manifest["title"],
            revision=revision + 1,
            updated_at=datetime.now(UTC),
        )
        return self.saved[slug]

    def link(self, slug: str, episode_id: str | None) -> Script:
        current = self.saved.get(slug)
        if current is None:
            raise UnknownScriptError(slug)
        self.saved[slug] = replace(current, episode_id=episode_id)
        return self.saved[slug]

    def delete(self, slug: str) -> None:
        self.saved.pop(slug, None)
