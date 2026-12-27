from sqlalchemy import text
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.scope import scoped
from kalam.domain.coverage import near_pattern, phrase_pattern, variant_pattern
from kalam.domain.models import (
    Collection,
    CorpusScope,
    PhraseHits,
    PhraseSample,
    Sense,
    Variant,
    spread_of,
)
from kalam.domain.normalize import normalize

LATIN_TOKEN = "^[a-z][a-z0-9.+#-]*$"

COUNTS_BY_COLLECTION = """
    SELECT COALESCE(t.collection, :reference) AS collection, COALESCE(sum(regexp_count(c.key, :pattern)), 0)
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id
    WHERE c.key ~ :pattern {scope}
    GROUP BY 1
"""

SAMPLES = """
    SELECT c.video_id, v.title, c.start_s, c.text, COALESCE(t.collection, :reference) AS collection, v.source
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id
    WHERE c.key ~ :pattern {scope}
    ORDER BY (COALESCE(t.collection, :reference) = :own) DESC, regexp_count(c.key, :pattern) DESC, c.id
    LIMIT :limit
"""

SPREAD = """
    SELECT v.channel, c.video_id, v.source, sum(regexp_count(c.key, :pattern))
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id
    WHERE c.key ~ :pattern {scope}
    GROUP BY v.channel, c.video_id, v.source
"""

WORDS_BY_COLLECTION = """
    SELECT COALESCE(t.collection, :reference), COALESCE(sum(c.word_count), 0)
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id
    WHERE true {scope}
    GROUP BY 1
"""

VARIANTS = """
    SELECT m[1] AS form, count(*) AS n
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id,
    regexp_matches(c.text, :variants, 'g') AS m
    WHERE c.key ~ :pattern {scope}
    GROUP BY 1
    ORDER BY n DESC, form
    LIMIT :variant_limit
"""

CHUNK_TEXTS = """
    SELECT COALESCE(t.collection, :reference), c.video_id, c.text
    FROM chunks c
    JOIN videos v ON v.id = c.video_id
    LEFT JOIN transcripts t ON t.video_id = c.video_id
    WHERE true {scope}
    ORDER BY c.video_id, c.idx
"""

PHRASE_COUNTS = text(
    """
    SELECT p, (SELECT count(*) FROM chunks c WHERE c.tsv @@ phraseto_tsquery('arabic', p))
    FROM unnest(CAST(:phrases AS text[])) AS p
    """
)

VARIANT_LIMIT = 8

WORD_COUNTS = text(
    """
    SELECT w, count(*)
    FROM chunks c, regexp_split_to_table(c.key, '\\s+') AS w
    WHERE w = ANY(:words)
    GROUP BY w
    """
)

STEM_KNOWN = text(
    """
    WITH q AS (
        SELECT w, unnest(tsvector_to_array(to_tsvector('arabic', w))) AS stem
        FROM unnest(CAST(:words AS text[])) AS w
    )
    SELECT q.w, true
    FROM q
    WHERE q.stem IN (SELECT word FROM ts_stat('SELECT tsv FROM chunks'))
    GROUP BY q.w
    """
)

LATIN_TERMS = """
    WITH tokens AS (
        SELECT c.id AS chunk_id, c.video_id, tok.ord, tok.w, tok.w ~ :latin AS is_latin
        FROM chunks c
        JOIN videos v ON v.id = c.video_id
        LEFT JOIN transcripts t ON t.video_id = c.video_id,
        unnest(string_to_array(c.key, ' ')) WITH ORDINALITY AS tok(w, ord)
        WHERE true {scope}
    ),
    flagged AS (
        SELECT w, video_id, is_latin,
            COALESCE(lag(is_latin, 1) OVER win, false) AS p1,
            COALESCE(lag(is_latin, 2) OVER win, false) AS p2,
            COALESCE(lead(is_latin, 1) OVER win, false) AS n1,
            COALESCE(lead(is_latin, 2) OVER win, false) AS n2
        FROM tokens
        WINDOW win AS (PARTITION BY chunk_id ORDER BY ord)
    )
    SELECT w, count(*) AS n, count(DISTINCT video_id) AS videos
    FROM flagged
    WHERE is_latin AND NOT ((p1 AND p2) OR (p1 AND n1) OR (n1 AND n2))
    GROUP BY w
    HAVING count(*) >= :min_count AND count(DISTINCT video_id) >= :min_videos
    ORDER BY n DESC, w
"""


class PostgresLexicon:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def word_counts(self, words: list[str]) -> dict[str, int]:
        with Session(self.engine) as session:
            return {row[0]: row[1] for row in session.execute(WORD_COUNTS, {"words": words})}

    def stem_known(self, words: list[str]) -> dict[str, bool]:
        with Session(self.engine) as session:
            return {row[0]: row[1] for row in session.execute(STEM_KNOWN, {"words": words})}

    def phrase_hits(self, phrase: str, limit: int, scope: CorpusScope, sense: Sense) -> PhraseHits:
        key = normalize(phrase)
        near_keys = [normalize(word) for word in sense.near if normalize(word)]
        pattern = near_pattern(key, near_keys, sense.window) if near_keys else phrase_pattern(key)
        reference = Collection.REFERENCE.value
        with Session(self.engine) as session:
            statement, params = scoped(COUNTS_BY_COLLECTION, scope, reference)
            totals = {
                row[0]: int(row[1]) for row in session.execute(statement, {**params, "pattern": pattern})
            }
            statement, params = scoped(SAMPLES, scope, reference)
            rows = session.execute(
                statement, {**params, "pattern": pattern, "own": Collection.OWN.value, "limit": limit}
            ).all()
            statement, params = scoped(SPREAD, scope, reference)
            per_video = [
                (r[0], r[1], r[2], int(r[3]))
                for r in session.execute(statement, {**params, "pattern": pattern})
            ]
            statement, params = scoped(WORDS_BY_COLLECTION, scope, reference)
            words = {row[0]: int(row[1]) for row in session.execute(statement, params)}
            variants: tuple[Variant, ...] = ()
            if not near_keys:
                statement, params = scoped(VARIANTS, scope, reference)
                found = session.execute(
                    statement,
                    {
                        **params,
                        "pattern": pattern,
                        "variants": variant_pattern(key),
                        "variant_limit": VARIANT_LIMIT,
                    },
                )
                variants = tuple(Variant(row[0], int(row[1])) for row in found)
        samples = tuple(PhraseSample(r[0], r[1], r[2], r[3], Collection(r[4]), r[5]) for r in rows)
        return PhraseHits(
            phrase,
            totals.get(Collection.OWN.value, 0),
            totals.get(reference, 0),
            samples,
            spread_of(per_video),
            words,
            variants,
        )

    def chunk_texts(self, scope: CorpusScope) -> list[tuple[str, str, str]]:
        statement, params = scoped(CHUNK_TEXTS, scope, Collection.REFERENCE.value)
        with Session(self.engine) as session:
            return [(row[0], row[1], row[2]) for row in session.execute(statement, params)]

    def phrase_counts(self, phrases: list[str]) -> dict[str, int]:
        with Session(self.engine) as session:
            return {row[0]: int(row[1]) for row in session.execute(PHRASE_COUNTS, {"phrases": phrases})}

    def latin_terms(self, min_count: int, min_videos: int, scope: CorpusScope) -> list[tuple[str, int, int]]:
        statement, params = scoped(LATIN_TERMS, scope, Collection.REFERENCE.value)
        params.update({"latin": LATIN_TOKEN, "min_count": min_count, "min_videos": min_videos})
        with Session(self.engine) as session:
            return [(row[0], int(row[1]), int(row[2])) for row in session.execute(statement, params)]
