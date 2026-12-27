from sqlalchemy import delete, select, text, update
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import SpeakerTurnRow
from kalam.domain.speakers import Turn

MARKED = text("SELECT video_id FROM transcripts WHERE cues::text LIKE '%>>%' ORDER BY video_id")


class PostgresSpeakerStore:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def marked_videos(self) -> list[str]:
        with Session(self.engine) as session:
            return [row[0] for row in session.execute(MARKED)]

    def replace_turns(self, video_id: str, turns: list[Turn]) -> None:
        with Session(self.engine) as session, session.begin():
            names = {
                row.label: row.name
                for row in session.scalars(select(SpeakerTurnRow).where(SpeakerTurnRow.video_id == video_id))
                if row.name
            }
            session.execute(delete(SpeakerTurnRow).where(SpeakerTurnRow.video_id == video_id))
            session.add_all(
                SpeakerTurnRow(
                    video_id=video_id,
                    idx=turn.index,
                    start_s=turn.start,
                    end_s=turn.end,
                    label=turn.label,
                    name=names.get(turn.label),
                )
                for turn in turns
            )

    def set_names(self, video_id: str, names: dict[str, str]) -> int:
        changed = 0
        with Session(self.engine) as session, session.begin():
            for label, name in names.items():
                result = session.execute(
                    update(SpeakerTurnRow)
                    .where(SpeakerTurnRow.video_id == video_id, SpeakerTurnRow.label == label)
                    .values(name=name or None)
                )
                changed += result.rowcount
        return changed

    def turns(self, video_id: str) -> list[Turn]:
        query = select(SpeakerTurnRow).where(SpeakerTurnRow.video_id == video_id).order_by(SpeakerTurnRow.idx)
        with Session(self.engine) as session:
            return [Turn(r.idx, r.start_s, r.end_s, r.label, r.name) for r in session.scalars(query)]
