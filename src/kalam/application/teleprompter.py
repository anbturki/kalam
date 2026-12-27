import uuid
from collections.abc import Callable
from typing import Any

from kalam.domain.plan import UnknownPlanItemError
from kalam.domain.teleprompter import (
    Script,
    TeleprompterError,
    UnknownScriptError,
    check_manifest,
    check_slug,
    first_manifest,
)
from kalam.ports.plan import PlanStore
from kalam.ports.teleprompter import ScriptStore

SLUG_LENGTH = 12


def new_slug() -> str:
    return uuid.uuid4().hex[:SLUG_LENGTH]


class TeleprompterService:
    def __init__(self, store: ScriptStore, plan: PlanStore, make_slug: Callable[[], str] = new_slug) -> None:
        self.store = store
        self.plan = plan
        self.make_slug = make_slug

    def scripts(self, episode_id: str | None = None) -> list[Script]:
        if episode_id is None:
            return self.store.scripts()
        found = self.store.by_episode(episode_id)
        return [found] if found else []

    def script(self, slug: str) -> Script:
        found = self.store.script(slug)
        if found is None:
            raise UnknownScriptError(slug)
        return found

    def create(
        self, title: str, lines: list[str], slug: str | None = None, episode_id: str | None = None
    ) -> Script:
        name = check_slug(slug or self.make_slug())
        if not title.strip():
            raise TeleprompterError("a script needs a title")
        wording = [line for line in lines if line.strip()] or [title]
        if episode_id is not None:
            self.check_free(episode_id)
        return self.store.create(
            Script(name, title, first_manifest(name, title, wording), episode_id=episode_id)
        )

    def save(self, slug: str, manifest: Any, revision: int) -> Script:
        return self.store.save(slug, check_manifest(slug, manifest), revision)

    def link(self, slug: str, episode_id: str | None) -> Script:
        if episode_id is not None:
            self.check_free(episode_id, slug)
        return self.store.link(self.script(slug).slug, episode_id)

    def delete(self, slug: str) -> None:
        self.store.delete(self.script(slug).slug)

    def episode_title(self, script: Script) -> str | None:
        episode = self.plan.episode(script.episode_id) if script.episode_id else None
        return episode.title if episode else None

    def check_free(self, episode_id: str, slug: str | None = None) -> None:
        if self.plan.episode(episode_id) is None:
            raise UnknownPlanItemError(f"episode {episode_id}")
        taken = self.store.by_episode(episode_id)
        if taken is not None and taken.slug != slug:
            raise TeleprompterError(f'the episode already has the script "{taken.slug}"')
