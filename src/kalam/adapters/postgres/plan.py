from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import (
    PlanEpisodeRow,
    PlanPlaylistRow,
    PlanResourceRow,
    PlanSeriesRow,
    PlanSourceRow,
)
from kalam.domain.plan import (
    Episode,
    EpisodeStatus,
    Level,
    Playlist,
    PlaylistKind,
    PlaylistTree,
    Resource,
    Rule,
    Series,
    SeriesTree,
    Source,
    SourceStatus,
)


def series_of(row: PlanSeriesRow) -> Series:
    rules = tuple(Rule(item["rule"], item.get("why", "")) for item in row.rules)
    return Series(row.id, row.title, row.summary, row.pace, rules)


def playlist_of(row: PlanPlaylistRow) -> Playlist:
    return Playlist(
        row.id, row.series_id, row.name, PlaylistKind(row.kind), row.position, row.summary, row.url
    )


def episode_of(row: PlanEpisodeRow) -> Episode:
    return Episode(
        row.id, row.playlist_id, row.title, row.position, Level(row.level), row.problem, row.short,
        EpisodeStatus(row.status), row.url, row.notes,
    )  # fmt: skip


def source_of(row: PlanSourceRow) -> Source:
    return Source(
        row.id, row.series_id, row.course, row.playlist_id, row.length, row.lessons,
        SourceStatus(row.status), row.note, row.url,
    )  # fmt: skip


def resource_of(row: PlanResourceRow) -> Resource:
    return Resource(row.id, row.episode_id, row.title, row.kind, row.url, row.note, row.data, row.position)


def resource_values(resource: Resource) -> dict:
    return {
        "id": resource.id,
        "episode_id": resource.episode_id,
        "title": resource.title,
        "kind": resource.kind,
        "url": resource.url,
        "note": resource.note,
        "data": resource.data,
        "position": resource.position,
    }


def upsert(session: Session, row_type: type, values: dict) -> None:
    statement = insert(row_type).values(values)
    changed = {key: statement.excluded[key] for key in values if key != "id"}
    session.execute(statement.on_conflict_do_update(index_elements=["id"], set_=changed))


class PostgresPlanStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def all_series(self) -> list[Series]:
        with Session(self.engine) as session:
            rows = session.scalars(select(PlanSeriesRow).order_by(PlanSeriesRow.created_at))
            return [series_of(row) for row in rows]

    def series(self, series_id: str) -> Series | None:
        with Session(self.engine) as session:
            row = session.get(PlanSeriesRow, series_id)
            return series_of(row) if row else None

    def series_by_title(self, title: str) -> Series | None:
        with Session(self.engine) as session:
            row = session.scalar(select(PlanSeriesRow).where(PlanSeriesRow.title == title))
            return series_of(row) if row else None

    def save_series(self, series: Series) -> None:
        values = {
            "id": series.id,
            "title": series.title,
            "summary": series.summary,
            "pace": series.pace,
            "rules": [{"rule": rule.rule, "why": rule.why} for rule in series.rules],
        }
        with Session(self.engine) as session, session.begin():
            upsert(session, PlanSeriesRow, values)

    def delete_series(self, series_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(PlanSeriesRow).where(PlanSeriesRow.id == series_id))

    def save_tree(self, tree: SeriesTree) -> None:
        series = tree.series
        sources = [*tree.loose_sources, *(source for item in tree.playlists for source in item.sources)]
        with Session(self.engine) as session, session.begin():
            session.add(
                PlanSeriesRow(
                    id=series.id,
                    title=series.title,
                    summary=series.summary,
                    pace=series.pace,
                    rules=[{"rule": rule.rule, "why": rule.why} for rule in series.rules],
                )
            )
            session.flush()
            session.add_all(
                PlanPlaylistRow(
                    id=item.playlist.id, series_id=series.id, name=item.playlist.name, kind=item.playlist.kind.value,
                    position=item.playlist.position, summary=item.playlist.summary, url=item.playlist.url,
                )
                for item in tree.playlists
            )  # fmt: skip
            session.flush()
            session.add_all(
                PlanEpisodeRow(
                    id=e.id, playlist_id=e.playlist_id, title=e.title, position=e.position, level=e.level.value,
                    problem=e.problem, short=e.short, status=e.status.value, url=e.url, notes=e.notes,
                )
                for item in tree.playlists
                for e in item.episodes
            )  # fmt: skip
            session.flush()
            session.add_all(PlanResourceRow(**resource_values(resource)) for resource in tree.resources)
            session.add_all(
                PlanSourceRow(
                    id=s.id, series_id=series.id, playlist_id=s.playlist_id, course=s.course, length=s.length,
                    lessons=s.lessons, status=s.status.value, note=s.note, url=s.url,
                )
                for s in sources
            )  # fmt: skip

    def tree(self, series_id: str) -> SeriesTree | None:
        with Session(self.engine) as session:
            series_row = session.get(PlanSeriesRow, series_id)
            if series_row is None:
                return None
            playlists = session.scalars(
                select(PlanPlaylistRow)
                .where(PlanPlaylistRow.series_id == series_id)
                .order_by(PlanPlaylistRow.position)
            ).all()
            ids = [playlist.id for playlist in playlists]
            episodes = session.scalars(
                select(PlanEpisodeRow)
                .where(PlanEpisodeRow.playlist_id.in_(ids))
                .order_by(PlanEpisodeRow.position)
            ).all()
            sources = session.scalars(select(PlanSourceRow).where(PlanSourceRow.series_id == series_id)).all()
            resources = session.scalars(
                select(PlanResourceRow)
                .where(PlanResourceRow.episode_id.in_([row.id for row in episodes]))
                .order_by(PlanResourceRow.episode_id, PlanResourceRow.position)
            ).all()
            trees = tuple(
                PlaylistTree(
                    playlist_of(playlist),
                    tuple(episode_of(row) for row in episodes if row.playlist_id == playlist.id),
                    tuple(source_of(row) for row in sources if row.playlist_id == playlist.id),
                )
                for playlist in playlists
            )
            loose = tuple(source_of(row) for row in sources if row.playlist_id is None)
            return SeriesTree(
                series_of(series_row), trees, loose, tuple(resource_of(row) for row in resources)
            )

    def playlist(self, playlist_id: str) -> Playlist | None:
        with Session(self.engine) as session:
            row = session.get(PlanPlaylistRow, playlist_id)
            return playlist_of(row) if row else None

    def save_playlist(self, playlist: Playlist) -> None:
        values = {
            "id": playlist.id,
            "series_id": playlist.series_id,
            "name": playlist.name,
            "kind": playlist.kind.value,
            "position": playlist.position,
            "summary": playlist.summary,
            "url": playlist.url,
        }
        with Session(self.engine) as session, session.begin():
            upsert(session, PlanPlaylistRow, values)

    def delete_playlist(self, playlist_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(PlanPlaylistRow).where(PlanPlaylistRow.id == playlist_id))

    def order_playlists(self, series_id: str, ids: list[str]) -> None:
        with Session(self.engine) as session, session.begin():
            for position, playlist_id in enumerate(ids):
                session.execute(
                    update(PlanPlaylistRow)
                    .where(PlanPlaylistRow.id == playlist_id, PlanPlaylistRow.series_id == series_id)
                    .values(position=position)
                )

    def episode(self, episode_id: str) -> Episode | None:
        with Session(self.engine) as session:
            row = session.get(PlanEpisodeRow, episode_id)
            return episode_of(row) if row else None

    def save_episode(self, episode: Episode) -> None:
        values = {
            "id": episode.id,
            "playlist_id": episode.playlist_id,
            "title": episode.title,
            "position": episode.position,
            "level": episode.level.value,
            "problem": episode.problem,
            "short": episode.short,
            "status": episode.status.value,
            "url": episode.url,
            "notes": episode.notes,
        }
        with Session(self.engine) as session, session.begin():
            upsert(session, PlanEpisodeRow, values)

    def delete_episode(self, episode_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(PlanEpisodeRow).where(PlanEpisodeRow.id == episode_id))

    def order_episodes(self, playlist_id: str, ids: list[str]) -> None:
        with Session(self.engine) as session, session.begin():
            for position, episode_id in enumerate(ids):
                session.execute(
                    update(PlanEpisodeRow)
                    .where(PlanEpisodeRow.id == episode_id, PlanEpisodeRow.playlist_id == playlist_id)
                    .values(position=position)
                )

    def source(self, source_id: str) -> Source | None:
        with Session(self.engine) as session:
            row = session.get(PlanSourceRow, source_id)
            return source_of(row) if row else None

    def save_source(self, source: Source) -> None:
        values = {
            "id": source.id,
            "series_id": source.series_id,
            "playlist_id": source.playlist_id,
            "course": source.course,
            "length": source.length,
            "lessons": source.lessons,
            "status": source.status.value,
            "note": source.note,
            "url": source.url,
        }
        with Session(self.engine) as session, session.begin():
            upsert(session, PlanSourceRow, values)

    def delete_source(self, source_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(PlanSourceRow).where(PlanSourceRow.id == source_id))

    def episode_resources(self, episode_id: str) -> list[Resource]:
        with Session(self.engine) as session:
            rows = session.scalars(
                select(PlanResourceRow)
                .where(PlanResourceRow.episode_id == episode_id)
                .order_by(PlanResourceRow.position)
            )
            return [resource_of(row) for row in rows]

    def resource(self, resource_id: str) -> Resource | None:
        with Session(self.engine) as session:
            row = session.get(PlanResourceRow, resource_id)
            return resource_of(row) if row else None

    def save_resource(self, resource: Resource) -> None:
        with Session(self.engine) as session, session.begin():
            upsert(session, PlanResourceRow, resource_values(resource))

    def delete_resource(self, resource_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(PlanResourceRow).where(PlanResourceRow.id == resource_id))
