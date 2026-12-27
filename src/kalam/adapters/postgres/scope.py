from sqlalchemy import TextClause, text

from kalam.domain.models import CorpusScope

SOURCE_FILTER = "AND v.source = ANY(:sources)"
LANGUAGE_FILTER = "AND v.language = ANY(:languages)"
SPEAKER_FILTER = (
    "AND (SELECT COALESCE(sum(least(st.end_s, c.end_s) - greatest(st.start_s, c.start_s)), 0) "
    "FROM speaker_turns st WHERE st.video_id = c.video_id AND st.start_s < c.end_s AND st.end_s > c.start_s "
    "AND lower(COALESCE(st.name, st.label)) = ANY(:speakers)) "
    ">= GREATEST(0.5 * (c.end_s - c.start_s), 0.001)"
)
CHANNEL_FILTER = "AND v.channel = ANY(:channels)"
COLLECTION_FILTER = "AND COALESCE(t.collection, :reference) = :collection"
TAG_FILTER = (
    "AND (SELECT count(DISTINCT ct.tag) FROM channel_tags ct "
    "WHERE ct.channel = v.channel AND ct.tag = ANY(:tags)) = :tag_count"
)


def scoped(statement: str, scope: CorpusScope, reference: str) -> tuple[TextClause, dict[str, object]]:
    clauses: list[str] = []
    params: dict[str, object] = {"reference": reference}
    if scope.channels:
        clauses.append(CHANNEL_FILTER)
        params["channels"] = list(scope.channels)
    if scope.collection is not None:
        clauses.append(COLLECTION_FILTER)
        params["collection"] = scope.collection.value
    if scope.sources:
        clauses.append(SOURCE_FILTER)
        params["sources"] = [source.value for source in scope.sources]
    if scope.languages:
        clauses.append(LANGUAGE_FILTER)
        params["languages"] = list(scope.languages)
    if scope.speakers:
        clauses.append(SPEAKER_FILTER)
        params["speakers"] = [speaker.lower() for speaker in scope.speakers]
    if scope.tags:
        tags = sorted(set(scope.tags))
        clauses.append(TAG_FILTER)
        params["tags"] = tags
        params["tag_count"] = len(tags)
    return text(statement.format(scope=" ".join(clauses))), params
