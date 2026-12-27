from typing import Annotated, Any

from fastapi import APIRouter, Body, Response
from pydantic import BaseModel

from kalam.application.plan import PlanService
from kalam.application.plan_import import import_plan
from kalam.application.plan_view import to_plain
from kalam.domain.plan import SeriesTree

Changes = Annotated[dict[str, Any], Body()]
NO_CONTENT = 204


class OrderIn(BaseModel):
    ids: list[str]


class MoveIn(BaseModel):
    playlist_id: str


class ImportIn(BaseModel):
    markdown: str
    replace: bool = False


def summary(tree: SeriesTree) -> dict[str, Any]:
    return {
        **to_plain(tree.series),
        "playlists": len(tree.playlists),
        "episodes": len(tree.episodes),
        "progress": tree.progress(),
    }


def plan_router(plan: PlanService) -> APIRouter:
    router = APIRouter(prefix="/plan", tags=["plan"])

    @router.get("/series")
    def list_series() -> list[dict[str, Any]]:
        return [summary(plan.tree(series.id)) for series in plan.all_series()]

    @router.post("/series", status_code=201)
    def create_series(body: Changes) -> dict[str, Any]:
        series = plan.create_series(
            str(body.get("title", "")),
            str(body.get("summary", "")),
            str(body.get("pace", "")),
            body.get("rules"),
        )
        return to_plain(series)

    @router.post("/import", status_code=201)
    def import_document(body: ImportIn) -> dict[str, Any]:
        return to_plain(import_plan(plan, body.markdown, body.replace))

    @router.get("/series/{series_id}")
    def get_series(series_id: str) -> dict[str, Any]:
        tree = plan.tree(series_id)
        return {**to_plain(tree), "progress": tree.progress()}

    @router.patch("/series/{series_id}")
    def update_series(series_id: str, changes: Changes) -> dict[str, Any]:
        return to_plain(plan.update_series(series_id, changes))

    @router.delete("/series/{series_id}", status_code=NO_CONTENT)
    def delete_series(series_id: str) -> Response:
        plan.delete_series(series_id)
        return Response(status_code=NO_CONTENT)

    @router.post("/series/{series_id}/playlists", status_code=201)
    def add_playlist(series_id: str, body: Changes) -> dict[str, Any]:
        playlist = plan.add_playlist(
            series_id,
            str(body.get("name", "")),
            str(body.get("kind", "topic")),
            str(body.get("summary", "")),
            str(body.get("url", "")),
        )
        return to_plain(playlist)

    @router.put("/series/{series_id}/playlist-order")
    def order_playlists(series_id: str, body: OrderIn) -> dict[str, Any]:
        return to_plain(plan.reorder_playlists(series_id, body.ids))

    @router.post("/series/{series_id}/sources", status_code=201)
    def add_source(series_id: str, body: Changes) -> dict[str, Any]:
        details = {key: str(value) for key, value in body.items() if key not in {"course", "playlist_id"}}
        playlist_id = body.get("playlist_id")
        source = plan.add_source(
            series_id, str(body.get("course", "")), str(playlist_id) if playlist_id else None, **details
        )
        return to_plain(source)

    @router.patch("/playlists/{playlist_id}")
    def update_playlist(playlist_id: str, changes: Changes) -> dict[str, Any]:
        return to_plain(plan.update_playlist(playlist_id, changes))

    @router.delete("/playlists/{playlist_id}", status_code=NO_CONTENT)
    def delete_playlist(playlist_id: str) -> Response:
        plan.delete_playlist(playlist_id)
        return Response(status_code=NO_CONTENT)

    @router.post("/playlists/{playlist_id}/episodes", status_code=201)
    def add_episode(playlist_id: str, body: Changes) -> dict[str, Any]:
        episode = plan.add_episode(
            playlist_id,
            str(body.get("title", "")),
            str(body.get("level", "basics")),
            str(body.get("problem", "")),
            str(body.get("short", "")),
            str(body.get("notes", "")),
        )
        return to_plain(episode)

    @router.put("/playlists/{playlist_id}/episode-order")
    def order_episodes(playlist_id: str, body: OrderIn) -> list[dict[str, Any]]:
        return to_plain(plan.reorder_episodes(playlist_id, body.ids))

    @router.patch("/episodes/{episode_id}")
    def update_episode(episode_id: str, changes: Changes) -> dict[str, Any]:
        return to_plain(plan.update_episode(episode_id, changes))

    @router.post("/episodes/{episode_id}/move")
    def move_episode(episode_id: str, body: MoveIn) -> dict[str, Any]:
        return to_plain(plan.move_episode(episode_id, body.playlist_id))

    @router.delete("/episodes/{episode_id}", status_code=NO_CONTENT)
    def delete_episode(episode_id: str) -> Response:
        plan.delete_episode(episode_id)
        return Response(status_code=NO_CONTENT)

    @router.post("/episodes/{episode_id}/resources", status_code=201)
    def add_resource(episode_id: str, body: Changes) -> dict[str, Any]:
        details = {key: value for key, value in body.items() if key not in {"title", "kind"}}
        resource = plan.add_resource(
            episode_id, str(body.get("title", "")), str(body.get("kind", "link")), **details
        )
        return to_plain(resource)

    @router.patch("/resources/{resource_id}")
    def update_resource(resource_id: str, changes: Changes) -> dict[str, Any]:
        return to_plain(plan.update_resource(resource_id, changes))

    @router.delete("/resources/{resource_id}", status_code=NO_CONTENT)
    def delete_resource(resource_id: str) -> Response:
        plan.delete_resource(resource_id)
        return Response(status_code=NO_CONTENT)

    @router.patch("/sources/{source_id}")
    def update_source(source_id: str, changes: Changes) -> dict[str, Any]:
        return to_plain(plan.update_source(source_id, changes))

    @router.delete("/sources/{source_id}", status_code=NO_CONTENT)
    def delete_source(source_id: str) -> Response:
        plan.delete_source(source_id)
        return Response(status_code=NO_CONTENT)

    return router
