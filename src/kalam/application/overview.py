from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from kalam.domain.jobs import FINISHED, Job
from kalam.domain.workflow import RunRecord
from kalam.ports.index import ChunkIndex, IndexStats, VideoSummary
from kalam.ports.jobs import JobStore
from kalam.ports.store import TranscriptStore
from kalam.ports.vectors import VectorStore
from kalam.ports.workflows import WorkflowStore

LATEST_VIDEOS = 8
RECENT_JOBS = 12
RECENT_RUNS = 6
TOP_CHANNELS = 8
QUERIES = 8


@dataclass(frozen=True)
class Overview:
    transcripts: int
    indexed: IndexStats
    unindexed: int
    embedded: int
    model: str
    sources: dict[str, int]
    languages: dict[str, int]
    channels: list[tuple[str, int]]
    latest: list[VideoSummary]
    active_jobs: list[Job]
    recent_jobs: list[Job]
    runs: list[RunRecord]
    workflows: int


def build_overview(
    store: TranscriptStore,
    index: ChunkIndex,
    vectors: VectorStore,
    jobs: JobStore,
    workflows: WorkflowStore,
    model: str,
) -> Overview:
    with ThreadPoolExecutor(max_workers=QUERIES) as pool:
        stored = pool.submit(store.ids)
        listed = pool.submit(index.videos)
        stats = pool.submit(index.stats)
        embedded = pool.submit(vectors.embedded_count, model)
        recent = pool.submit(jobs.recent, RECENT_JOBS)
        active = pool.submit(jobs.unfinished)
        runs = pool.submit(workflows.runs, None, RECENT_RUNS)
        definitions = pool.submit(workflows.definitions)

    videos = listed.result()
    transcripts = len(stored.result())
    channels = Counter(video.channel for video in videos if video.channel).most_common(TOP_CHANNELS)
    return Overview(
        transcripts=transcripts,
        indexed=stats.result(),
        unindexed=max(0, transcripts - len(videos)),
        embedded=embedded.result(),
        model=model,
        sources=dict(Counter(video.source for video in videos)),
        languages=dict(Counter(video.language for video in videos)),
        channels=channels,
        latest=videos[:LATEST_VIDEOS],
        active_jobs=active.result(),
        recent_jobs=[job for job in recent.result() if job.status in FINISHED],
        runs=runs.result(),
        workflows=len(definitions.result()),
    )
