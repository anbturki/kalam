from kalam.domain.chunk import timed_words
from kalam.domain.recording_diff import ScriptDiff, compare_script
from kalam.ports.store import TranscriptStore


def compare_recording(store: TranscriptStore, video_id: str, script: str) -> ScriptDiff:
    return compare_script(script, timed_words(store.load(video_id)))
