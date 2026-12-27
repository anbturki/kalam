from typing import Protocol


class ChannelTags(Protocol):
    def set_tags(self, channel: str, tags: list[str]) -> None: ...

    def all(self) -> dict[str, list[str]]: ...
