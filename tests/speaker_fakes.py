from kalam.domain.speakers import Turn


class MemorySpeakerStore:
    def __init__(self) -> None:
        self.by_video: dict[str, list[Turn]] = {}

    def marked_videos(self) -> list[str]:
        return list(self.by_video)

    def replace_turns(self, video_id: str, turns: list[Turn]) -> None:
        self.by_video[video_id] = list(turns)

    def set_names(self, video_id: str, names: dict[str, str]) -> int:
        turns = self.by_video.get(video_id, [])
        self.by_video[video_id] = [
            Turn(t.index, t.start, t.end, t.label, names.get(t.label, t.name)) for t in turns
        ]
        return sum(1 for t in turns if t.label in names)

    def turns(self, video_id: str) -> list[Turn]:
        return self.by_video.get(video_id, [])
