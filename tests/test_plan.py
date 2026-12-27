import itertools

import pytest
from plan_fakes import MemoryPlanStore

from kalam.application.plan import PlanService
from kalam.domain.plan import EpisodeStatus, Level, PlanError, SourceStatus, UnknownPlanItemError


@pytest.fixture
def plan():
    counter = itertools.count(1)
    return PlanService(MemoryPlanStore(), lambda: f"id{next(counter)}")


def test_a_series_needs_a_unique_title(plan):
    plan.create_series("AWS", rules=[{"rule": "no copying", "why": "owned"}])
    with pytest.raises(PlanError):
        plan.create_series("AWS")
    with pytest.raises(PlanError):
        plan.create_series("  ")
    assert plan.all_series()[0].rules[0].why == "owned"


def test_playlists_and_episodes_are_appended_in_order(plan):
    series = plan.create_series("AWS")
    basics = plan.add_playlist(series.id, "Basics")
    security = plan.add_playlist(series.id, "Security", summary="IAM")
    first = plan.add_episode(basics.id, "What is cloud")
    second = plan.add_episode(basics.id, "Regions", level="architect")

    tree = plan.tree(series.id)

    assert [t.playlist.name for t in tree.playlists] == ["Basics", "Security"]
    assert [e.position for e in tree.playlists[0].episodes] == [0, 1]
    assert second.level is Level.ARCHITECT
    assert security.position == 1 and first.status is EpisodeStatus.IDEA


def test_updates_patch_only_allowed_fields_and_convert_enums(plan):
    series = plan.create_series("AWS")
    playlist = plan.add_playlist(series.id, "Basics")
    episode = plan.add_episode(playlist.id, "One")

    updated = plan.update_episode(episode.id, {"status": "published", "url": "https://y.t/1"})

    assert updated.status is EpisodeStatus.PUBLISHED and updated.url == "https://y.t/1"
    with pytest.raises(PlanError):
        plan.update_episode(episode.id, {"playlist_id": "other"})
    with pytest.raises(PlanError):
        plan.update_episode(episode.id, {"status": "nonsense"})
    with pytest.raises(PlanError):
        plan.update_episode(episode.id, {"colour": "red"})


def test_reordering_must_list_every_item_once(plan):
    series = plan.create_series("AWS")
    playlist = plan.add_playlist(series.id, "Basics")
    a = plan.add_episode(playlist.id, "A")
    b = plan.add_episode(playlist.id, "B")

    assert [e.id for e in plan.reorder_episodes(playlist.id, [b.id, a.id])] == [b.id, a.id]
    with pytest.raises(PlanError):
        plan.reorder_episodes(playlist.id, [a.id])


def test_an_episode_can_move_to_another_playlist(plan):
    series = plan.create_series("AWS")
    basics = plan.add_playlist(series.id, "Basics")
    security = plan.add_playlist(series.id, "Security")
    episode = plan.add_episode(basics.id, "IAM intro")

    plan.move_episode(episode.id, security.id)

    tree = plan.tree(series.id)
    assert tree.playlists[0].episodes == ()
    assert [e.title for e in tree.playlists[1].episodes] == ["IAM intro"]


def test_sources_attach_to_a_playlist_and_survive_its_deletion(plan):
    series = plan.create_series("AWS")
    playlist = plan.add_playlist(series.id, "Security")
    source = plan.add_source(series.id, "Intro to IAM", playlist.id, length="10m", status="repeat")

    assert source.status is SourceStatus.REPEAT
    plan.delete_playlist(playlist.id)
    assert [s.id for s in plan.tree(series.id).loose_sources] == [source.id]


def test_unknown_ids_are_reported(plan):
    with pytest.raises(UnknownPlanItemError):
        plan.tree("missing")
    with pytest.raises(UnknownPlanItemError):
        plan.add_episode("missing", "x")
    with pytest.raises(UnknownPlanItemError):
        plan.delete_source("missing")


def test_every_plan_operation_is_an_mcp_tool(plan):
    from kalam.adapters.mcp_plan import register_plan_tools

    tools = {}

    class Recorder:
        def tool(self):
            def register(function):
                tools[function.__name__] = function
                return function

            return register

    register_plan_tools(Recorder(), plan)

    series = tools["create_series"]("AWS")
    playlist = tools["add_playlist"](series["id"], "Basics")
    episode = tools["add_episode"](playlist["id"], "One")
    tools["update_episode"](episode["id"], {"status": "published"})

    listed = tools["list_series"]()
    assert listed[0]["progress"]["published"] == 1
    assert tools["get_series"](series["id"])["playlists"][0]["episodes"][0]["title"] == "One"
    assert {
        "create_series", "update_series", "delete_series", "add_playlist", "update_playlist", "delete_playlist",
        "reorder_playlists", "add_episode", "update_episode", "delete_episode", "reorder_episodes", "move_episode",
        "add_source", "update_source", "delete_source", "add_resource", "update_resource", "delete_resource",
        "import_plan_markdown", "list_series", "get_series",
    } <= set(tools)  # fmt: skip


def test_resources_are_generic_records_linked_to_an_episode(plan):
    series = plan.create_series("AWS")
    playlist = plan.add_playlist(series.id, "Security")
    episode = plan.add_episode(playlist.id, "Root user")

    doc = plan.add_resource(episode.id, "IAM docs", "doc", url="https://docs.aws.amazon.com/iam")
    clip = plan.add_resource(
        episode.id,
        "What I said about MFA",
        "transcript",
        data={"video_id": "abc", "start": 62.5, "channel": "mine"},
    )
    custom = plan.add_resource(
        episode.id, "Quiz bank", "anything-you-like", data={"questions": 40, "tags": ["iam", "mfa"]}
    )

    tree = plan.tree(series.id)
    assert [r.title for r in tree.resources] == ["IAM docs", "What I said about MFA", "Quiz bank"]
    assert clip.data["start"] == 62.5 and clip.position == 1
    assert custom.kind == "anything-you-like" and custom.data["tags"] == ["iam", "mfa"]

    plan.update_resource(doc.id, {"note": "read first", "data": {"read": "yes"}})
    assert plan.store.resource(doc.id).data == {"read": "yes"}
    with pytest.raises(PlanError):
        plan.update_resource(doc.id, {"episode_id": "other"})
    with pytest.raises(PlanError):
        plan.update_resource(doc.id, {"data": ["not", "an", "object"]})

    plan.delete_episode(episode.id)
    assert plan.tree(series.id).resources == ()
    with pytest.raises(UnknownPlanItemError):
        plan.add_resource("missing", "x")


@pytest.mark.parametrize(
    "link", ["javascript:alert(1)", "data:text/html,x", "//evil.example", "ftp://host/file"]
)
def test_links_that_are_not_http_are_rejected(plan, link):
    series = plan.create_series("AWS")
    playlist = plan.add_playlist(series.id, "Intro")
    episode = plan.add_episode(playlist.id, "One")

    with pytest.raises(PlanError):
        plan.add_resource(episode.id, "Doc", url=link)
    with pytest.raises(PlanError):
        plan.add_playlist(series.id, "Other", url=link)
    resource = plan.add_resource(episode.id, "Doc", url="https://example.com/a")
    with pytest.raises(PlanError):
        plan.update_resource(resource.id, {"url": link})
    assert plan.update_resource(resource.id, {"url": ""}).url == ""
