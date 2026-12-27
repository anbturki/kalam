from typing import Any, Protocol

from kalam.application.plan import PlanService
from kalam.application.plan_import import import_plan
from kalam.application.plan_view import to_plain
from kalam.domain.plan import Level, PlaylistKind


class ToolServer(Protocol):
    def tool(self) -> Any: ...


def register_plan_tools(server: ToolServer, plan: PlanService) -> None:
    @server.tool()
    def list_series() -> list[dict]:
        """All planned video series with playlist and episode counts and progress by status."""
        found = []
        for series in plan.all_series():
            tree = plan.tree(series.id)
            found.append(
                {
                    **to_plain(series),
                    "playlists": len(tree.playlists),
                    "episodes": len(tree.episodes),
                    "progress": tree.progress(),
                }
            )
        return found

    @server.tool()
    def get_series(series_id: str) -> dict:
        """One series with its playlists, their episodes in order, and their source courses."""
        tree = plan.tree(series_id)
        return {**to_plain(tree), "progress": tree.progress()}

    @server.tool()
    def create_series(title: str, summary: str = "", pace: str = "", rules: list[dict] | None = None) -> dict:
        """Start a new series. rules is a list of {rule, why}."""
        return to_plain(plan.create_series(title, summary, pace, rules))

    @server.tool()
    def update_series(series_id: str, changes: dict[str, Any]) -> dict:
        """Change a series. Allowed fields: title, summary, pace, rules."""
        return to_plain(plan.update_series(series_id, changes))

    @server.tool()
    def delete_series(series_id: str) -> str:
        """Delete a series with all its playlists, episodes and sources."""
        plan.delete_series(series_id)
        return "deleted"

    @server.tool()
    def add_playlist(
        series_id: str, name: str, kind: PlaylistKind = PlaylistKind.TOPIC, summary: str = "", url: str = ""
    ) -> dict:
        """Add a playlist at the end of a series. kind is topic, umbrella or shorts."""
        return to_plain(plan.add_playlist(series_id, name, kind.value, summary, url))

    @server.tool()
    def update_playlist(playlist_id: str, changes: dict[str, Any]) -> dict:
        """Change a playlist. Allowed fields: name, kind, summary, url (the YouTube link)."""
        return to_plain(plan.update_playlist(playlist_id, changes))

    @server.tool()
    def delete_playlist(playlist_id: str) -> str:
        """Delete a playlist and its episodes. Its sources are kept, unattached."""
        plan.delete_playlist(playlist_id)
        return "deleted"

    @server.tool()
    def reorder_playlists(series_id: str, playlist_ids: list[str]) -> dict:
        """Set the playlist order. List every playlist id of the series exactly once."""
        return to_plain(plan.reorder_playlists(series_id, playlist_ids))

    @server.tool()
    def add_episode(
        playlist_id: str,
        title: str,
        level: Level = Level.BASICS,
        problem: str = "",
        short: str = "",
        notes: str = "",
    ) -> dict:
        """Add an episode (one video) at the end of a playlist. problem is what is on the board, short is the Short idea."""
        return to_plain(plan.add_episode(playlist_id, title, level.value, problem, short, notes))

    @server.tool()
    def update_episode(episode_id: str, changes: dict[str, Any]) -> dict:
        """Change an episode. Allowed fields: title, level (basics, architect), problem, short, status (idea, outlined, scripted, recorded, published), url, notes."""
        return to_plain(plan.update_episode(episode_id, changes))

    @server.tool()
    def delete_episode(episode_id: str) -> str:
        """Delete an episode."""
        plan.delete_episode(episode_id)
        return "deleted"

    @server.tool()
    def reorder_episodes(playlist_id: str, episode_ids: list[str]) -> list[dict]:
        """Set the episode order of a playlist. List every episode id of the playlist exactly once."""
        return to_plain(plan.reorder_episodes(playlist_id, episode_ids))

    @server.tool()
    def move_episode(episode_id: str, playlist_id: str) -> dict:
        """Move an episode to the end of another playlist."""
        return to_plain(plan.move_episode(episode_id, playlist_id))

    @server.tool()
    def add_resource(
        episode_id: str,
        title: str,
        kind: str = "link",
        url: str = "",
        note: str = "",
        data: dict[str, Any] | None = None,
    ) -> dict:
        """Attach a resource to an episode. kind is free text (link, doc, course, transcript, note, anything). data is any key/value object, e.g. {"video_id": "...", "start": 62.5} for a transcript passage."""
        return to_plain(plan.add_resource(episode_id, title, kind, url=url, note=note, data=data or {}))

    @server.tool()
    def update_resource(resource_id: str, changes: dict[str, Any]) -> dict:
        """Change a resource. Allowed fields: title, kind, url, note, data (replaces the whole object)."""
        return to_plain(plan.update_resource(resource_id, changes))

    @server.tool()
    def delete_resource(resource_id: str) -> str:
        """Remove a resource from its episode."""
        plan.delete_resource(resource_id)
        return "deleted"

    @server.tool()
    def add_source(
        series_id: str, course: str, playlist_id: str | None = None, details: dict[str, str] | None = None
    ) -> dict:
        """Record a source course for a series, optionally under a playlist. details may hold length, lessons, status (used, repeat, dropped), note, url."""
        return to_plain(plan.add_source(series_id, course, playlist_id, **(details or {})))

    @server.tool()
    def update_source(source_id: str, changes: dict[str, Any]) -> dict:
        """Change a source. Allowed fields: course, length, lessons, status (used, repeat, dropped), note, url."""
        return to_plain(plan.update_source(source_id, changes))

    @server.tool()
    def delete_source(source_id: str) -> str:
        """Delete a source."""
        plan.delete_source(source_id)
        return "deleted"

    @server.tool()
    def import_plan_markdown(markdown: str, replace: bool = False) -> dict:
        """Create a series from a plan document in markdown (title, playlist table, course table, episode tables, rules). Refuses a title that exists unless replace is true."""
        return to_plain(import_plan(plan, markdown, replace))
