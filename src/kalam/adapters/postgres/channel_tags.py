from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from kalam.adapters.postgres.connection import connect
from kalam.adapters.postgres.tables import ChannelTagRow


class PostgresChannelTags:
    def __init__(self, url: str) -> None:
        self.engine = connect(url)

    def set_tags(self, channel: str, tags: list[str]) -> None:
        with Session(self.engine) as session, session.begin():
            session.execute(delete(ChannelTagRow).where(ChannelTagRow.channel == channel))
            session.add_all(ChannelTagRow(channel=channel, tag=tag) for tag in sorted(set(tags)))

    def all(self) -> dict[str, list[str]]:
        found: dict[str, list[str]] = {}
        with Session(self.engine) as session:
            for row in session.scalars(
                select(ChannelTagRow).order_by(ChannelTagRow.channel, ChannelTagRow.tag)
            ):
                found.setdefault(row.channel, []).append(row.tag)
        return found
