from typing import Annotated, Any

from fastapi import APIRouter, Body, Query, Response
from pydantic import BaseModel

from kalam.application.teleprompter import TeleprompterService
from kalam.domain.teleprompter import Script, TeleprompterError, counts

Fields = Annotated[dict[str, Any], Body()]
NO_CONTENT = 204


class ScriptIn(BaseModel):
    title: str = ""
    lines: list[str] | None = None
    slug: str | None = None
    episode_id: str | None = None


class LinkIn(BaseModel):
    episode_id: str | None = None


def summary(teleprompter: TeleprompterService, script: Script) -> dict[str, Any]:
    return {
        "slug": script.slug,
        "title": script.title,
        "episode_id": script.episode_id,
        "episode_title": teleprompter.episode_title(script),
        "revision": script.revision,
        "updated_at": script.updated_at.isoformat() if script.updated_at else None,
        **counts(script.manifest),
    }


def detail(teleprompter: TeleprompterService, script: Script) -> dict[str, Any]:
    return {**summary(teleprompter, script), "manifest": script.manifest}


def teleprompter_router(teleprompter: TeleprompterService) -> APIRouter:
    router = APIRouter(prefix="/teleprompter", tags=["teleprompter"])

    @router.get("/scripts")
    def list_scripts(episode_id: Annotated[str | None, Query()] = None) -> list[dict[str, Any]]:
        return [summary(teleprompter, script) for script in teleprompter.scripts(episode_id)]

    @router.post("/scripts", status_code=201)
    def create_script(body: ScriptIn) -> dict[str, Any]:
        script = teleprompter.create(body.title, body.lines or [], body.slug or None, body.episode_id or None)
        return detail(teleprompter, script)

    @router.get("/scripts/{slug}")
    def get_script(slug: str) -> dict[str, Any]:
        return detail(teleprompter, teleprompter.script(slug))

    @router.put("/scripts/{slug}")
    def save_script(slug: str, body: Fields) -> dict[str, Any]:
        revision = body.get("revision")
        if type(revision) is not int:
            raise TeleprompterError("revision is required")
        return detail(teleprompter, teleprompter.save(slug, body.get("manifest"), revision))

    @router.put("/scripts/{slug}/episode")
    def link_episode(slug: str, body: LinkIn) -> dict[str, Any]:
        return detail(teleprompter, teleprompter.link(slug, body.episode_id or None))

    @router.delete("/scripts/{slug}", status_code=NO_CONTENT)
    def delete_script(slug: str) -> Response:
        teleprompter.delete(slug)
        return Response(status_code=NO_CONTENT)

    return router
