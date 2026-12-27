from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.scope import scoped
from kalam.domain.models import Collection, CorpusScope, Cue
from kalam.ports.pace import PaceRow

PACE_ROWS = """
    SELECT t.video_id, v.title, v.channel, v.source, t.cues
    FROM transcripts t
    JOIN videos v ON v.id = t.video_id
    WHERE true {scope}
"""


class PostgresPaceSource:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def rows(self, scope: CorpusScope) -> list[PaceRow]:
        statement, params = scoped(PACE_ROWS, scope, Collection.REFERENCE.value)
        with Session(self.engine) as session:
            return [
                PaceRow(row[0], row[1], row[2], row[3], tuple(Cue(**cue) for cue in row[4]))
                for row in session.execute(statement, params)
            ]
