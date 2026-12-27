import os
import uuid

import pytest

from kalam.adapters.postgres.plan import PostgresPlanStore
from kalam.domain.plan import Episode, EpisodeStatus, Playlist, Rule, Series, Source, SourceStatus

pytestmark = pytest.mark.skipif(not os.environ.get("DATABASE_URL"), reason="needs DATABASE_URL")


@pytest.fixture
def store():
    from kalam.config import database_url

    plan = PostgresPlanStore(database_url())
    series_id = uuid.uuid4().hex
    plan.save_series(
        Series(series_id, f"test {series_id}", "summary", "weekly", (Rule("no copying", "owned"),))
    )
    yield plan, series_id
    plan.delete_series(series_id)


def test_a_series_tree_holds_ordered_playlists_episodes_and_sources(store):
    plan, series_id = store
    first, second = uuid.uuid4().hex, uuid.uuid4().hex
    plan.save_playlist(Playlist(first, series_id, "Basics", position=1))
    plan.save_playlist(Playlist(second, series_id, "Security", position=0))
    episode_a, episode_b = uuid.uuid4().hex, uuid.uuid4().hex
    plan.save_episode(Episode(episode_a, first, "One", position=0))
    plan.save_episode(Episode(episode_b, first, "Two", position=1))
    plan.save_source(
        Source(uuid.uuid4().hex, series_id, "Course", first, "40m", "Regions", SourceStatus.USED)
    )

    tree = plan.tree(series_id)

    assert [t.playlist.name for t in tree.playlists] == ["Security", "Basics"]
    assert [e.title for e in tree.playlists[1].episodes] == ["One", "Two"]
    assert tree.playlists[1].sources[0].course == "Course"
    assert tree.series.rules == (Rule("no copying", "owned"),)

    plan.order_episodes(first, [episode_b, episode_a])
    plan.save_episode(
        Episode(episode_a, first, "One", position=1, status=EpisodeStatus.PUBLISHED, url="https://y.t/1")
    )
    after = plan.tree(series_id)
    assert [e.title for e in after.playlists[1].episodes] == ["Two", "One"]
    assert after.playlists[1].episodes[1].status is EpisodeStatus.PUBLISHED


def test_deleting_a_playlist_removes_its_episodes_and_keeps_its_sources(store):
    plan, series_id = store
    playlist_id = uuid.uuid4().hex
    plan.save_playlist(Playlist(playlist_id, series_id, "Temp"))
    plan.save_episode(Episode(uuid.uuid4().hex, playlist_id, "Gone"))
    source_id = uuid.uuid4().hex
    plan.save_source(Source(source_id, series_id, "Kept", playlist_id))

    plan.delete_playlist(playlist_id)

    tree = plan.tree(series_id)
    assert tree.playlists == ()
    assert [s.id for s in tree.loose_sources] == [source_id]


def test_a_whole_tree_saves_in_one_go(store):
    from kalam.domain.plan import PlaylistTree, SeriesTree

    plan, _ = store
    series_id = uuid.uuid4().hex
    playlist_id = uuid.uuid4().hex
    tree = SeriesTree(
        Series(series_id, f"bulk {series_id}"),
        (
            PlaylistTree(
                Playlist(playlist_id, series_id, "P", position=0),
                (Episode(uuid.uuid4().hex, playlist_id, "E", position=0),),
                (Source(uuid.uuid4().hex, series_id, "C", playlist_id),),
            ),
        ),
        (Source(uuid.uuid4().hex, series_id, "Loose"),),
    )
    try:
        plan.save_tree(tree)
        saved = plan.tree(series_id)
        assert [e.title for e in saved.playlists[0].episodes] == ["E"]
        assert saved.playlists[0].sources[0].course == "C" and saved.loose_sources[0].course == "Loose"
    finally:
        plan.delete_series(series_id)


def test_a_resource_keeps_its_free_form_data_and_follows_the_episode(store):
    from kalam.domain.plan import Resource

    plan, series_id = store
    playlist_id, episode_id = uuid.uuid4().hex, uuid.uuid4().hex
    plan.save_playlist(Playlist(playlist_id, series_id, "P"))
    plan.save_episode(Episode(episode_id, playlist_id, "E"))
    data = {"video_id": "abc", "start": 62.5, "tags": ["iam", "mfa"], "nested": {"ok": True}}
    plan.save_resource(
        Resource(uuid.uuid4().hex, episode_id, "Clip", "transcript", "https://x.test", "note", data)
    )

    tree = plan.tree(series_id)

    assert tree.resources[0].data == data and tree.resources[0].kind == "transcript"
    assert [r.title for r in plan.episode_resources(episode_id)] == ["Clip"]
    plan.delete_episode(episode_id)
    assert plan.tree(series_id).resources == ()
