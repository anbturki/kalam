from dataclasses import dataclass

from kalam.application.plan import IdFactory, PlanService
from kalam.domain.plan import Episode, PlanError, Playlist, PlaylistTree, Rule, Series, SeriesTree, Source
from kalam.domain.plan_import import ParsedPlan, ParsedSource, parse_plan


@dataclass(frozen=True)
class ImportResult:
    series_id: str
    title: str
    playlists: int
    episodes: int
    sources: int
    rules: int
    ignored: list[str]


def import_plan(plan: PlanService, markdown: str, replace: bool = False) -> ImportResult:
    parsed = parse_plan(markdown)
    existing = plan.store.series_by_title(parsed.title)
    if existing and not replace:
        raise PlanError(
            f"a series called {parsed.title!r} already exists; import with replace to overwrite it"
        )
    if existing:
        plan.delete_series(existing.id)
    return create_from(plan, parsed)


def create_from(plan: PlanService, parsed: ParsedPlan) -> ImportResult:
    make_id = plan.make_id
    series = Series(
        make_id(),
        parsed.title.strip(),
        parsed.summary,
        rules=tuple(Rule(rule, why) for rule, why in parsed.rules),
    )
    trees = []
    for position, item in enumerate(parsed.playlists):
        playlist = Playlist(make_id(), series.id, item.name, item.kind, position, item.summary)
        episodes = tuple(
            Episode(make_id(), playlist.id, e.title, index, e.level, e.problem, e.short)
            for index, e in enumerate(item.episodes)
        )
        trees.append(
            PlaylistTree(
                playlist, episodes, tuple(source_of(s, series.id, playlist.id, make_id) for s in item.sources)
            )
        )
    loose = tuple(source_of(s, series.id, None, make_id) for s in parsed.loose_sources)
    tree = SeriesTree(series, tuple(trees), loose)
    plan.store.save_tree(tree)
    sources = len(loose) + sum(len(item.sources) for item in trees)
    return ImportResult(
        series.id, parsed.title, len(trees), len(tree.episodes), sources, len(parsed.rules), parsed.ignored
    )


def source_of(item: ParsedSource, series_id: str, playlist_id: str | None, make_id: IdFactory) -> Source:
    return Source(
        make_id(), series_id, item.course, playlist_id, item.length, item.lessons, item.status, item.note
    )
