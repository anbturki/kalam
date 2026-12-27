from dataclasses import asdict
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from kalam.adapters.embedders import EmbedModel
from kalam.application.export import ExportFormat
from kalam.application.jobs import Job, JobKind, JobStatus
from kalam.application.overview import Overview
from kalam.application.ranking import SearchMode
from kalam.config import embed_model, spoken_language, videos_at_once
from kalam.domain.jobs import PIPELINE
from kalam.domain.links import youtube_link
from kalam.domain.job_live import JobLive
from kalam.domain.models import Check, Passage
from kalam.domain.settings import Language
from kalam.domain.translate_edits import EditSource, TranslationEdit, TranslationRecord
from kalam.domain.workflow import Destination, RunRecord, WorkflowDef
from kalam.ports.index import IndexStats, VideoSummary


class PassageOut(BaseModel):
    video_id: str
    title: str
    start: float
    end: float
    text: str
    url: str

    @classmethod
    def of(cls, passage: Passage) -> "PassageOut":
        return cls(
            video_id=passage.video_id,
            title=passage.title,
            start=passage.start,
            end=passage.end,
            text=passage.text,
            url=passage.url,
        )


class VideoOut(BaseModel):
    video_id: str
    title: str
    channel: str
    upload_date: str
    source: str
    language: str
    chunks: int
    words: int
    indexed: bool = True

    @classmethod
    def of(cls, video: VideoSummary, indexed: bool = True) -> "VideoOut":
        return cls(
            video_id=video.id,
            title=video.title,
            channel=video.channel,
            upload_date=video.upload_date,
            source=video.source,
            language=video.language,
            chunks=video.chunks,
            words=video.words,
            indexed=indexed,
        )


class StatsOut(BaseModel):
    transcripts: int
    videos: int
    chunks: int
    words: int

    @classmethod
    def of(cls, transcripts: int, stats: IndexStats) -> "StatsOut":
        return cls(transcripts=transcripts, videos=stats.videos, chunks=stats.chunks, words=stats.words)


class CueOut(BaseModel):
    start: float
    end: float
    text: str


class TranscriptOut(BaseModel):
    video_id: str
    title: str
    url: str
    language: str
    source: str
    cues: list[CueOut]


MAX_CONCURRENCY = 8


def pipeline_kind(kind: JobKind) -> JobKind:
    if kind not in PIPELINE:
        raise ValueError(f"choose one of {', '.join(PIPELINE)}")
    return kind


class JobRequest(BaseModel):
    kind: Annotated[JobKind, AfterValidator(pipeline_kind)]
    urls: list[Annotated[str, AfterValidator(youtube_link)]] = []
    language: Language = Field(default_factory=spoken_language)
    whisper: bool = False
    own: bool = False
    concurrency: int = Field(default_factory=videos_at_once, ge=1, le=MAX_CONCURRENCY)
    model: EmbedModel = Field(default_factory=embed_model)
    mode: SearchMode = SearchMode.HYBRID


class SnapshotOut(BaseModel):
    events: list[dict[str, object]]
    cursor: int


class JobLiveOut(BaseModel):
    stage: str | None
    percent: int | None
    position: int | None
    of: int | None
    videos_per_minute: float | None
    eta_seconds: int | None
    last_event_at: float | None

    @classmethod
    def of_live(cls, live: JobLive) -> "JobLiveOut":
        return cls(**asdict(live))


class JobOut(BaseModel):
    id: str
    kind: JobKind
    status: JobStatus
    title: str
    progress: dict[str, int]
    error: str | None
    created_at: str
    started_at: str | None
    finished_at: str | None
    events: int
    live: JobLiveOut | None = None

    @classmethod
    def of(cls, job: Job, live: JobLive | None = None) -> "JobOut":
        return cls(
            id=job.id,
            kind=job.kind,
            status=job.status,
            title=job.title,
            progress=job.progress,
            error=job.error,
            created_at=job.created_at,
            started_at=job.started_at,
            finished_at=job.finished_at,
            events=job.event_count,
            live=JobLiveOut.of_live(live) if live else None,
        )


class ModelsOut(BaseModel):
    models: list[EmbedModel]
    modes: list[SearchMode]
    formats: list[ExportFormat]
    languages: list[Language]
    default_model: EmbedModel
    default_language: Language
    default_videos_at_once: int
    max_upload_mb: int


class CheckOut(BaseModel):
    name: str
    ok: bool
    detail: str

    @classmethod
    def of(cls, check: Check) -> "CheckOut":
        return cls(name=check.name, ok=check.ok, detail=check.detail)


class StepSummary(BaseModel):
    id: str
    kind: str


class InputOut(BaseModel):
    name: str
    label: str
    type: str
    options: list[str]
    default: str


class WorkflowSummary(BaseModel):
    name: str
    title: str
    description: str
    inputs: list[InputOut]
    steps: list[StepSummary]

    @classmethod
    def of(cls, workflow: WorkflowDef) -> "WorkflowSummary":
        return cls(
            name=workflow.name,
            title=workflow.title,
            description=workflow.description,
            inputs=[
                InputOut(
                    name=i.name, label=i.label, type=i.type.value, options=list(i.options), default=i.default
                )
                for i in workflow.inputs
            ],
            steps=[StepSummary(id=s.id, kind=s.kind.value) for s in workflow.steps],
        )


class TranslateRequest(BaseModel):
    english: str
    destination: Destination = Destination.DOC


class SuggestIn(BaseModel):
    english: str
    arabic: str
    word: str
    context: str


class SuggestionOut(BaseModel):
    word: str
    note: str
    corpus: str


class EditIn(BaseModel):
    job_id: str
    english: str
    context: str
    from_word: str
    to_word: str
    source: EditSource
    before_text: str
    after_text: str


class EditOut(EditIn):
    id: str
    created_at: str

    @classmethod
    def of(cls, edit: TranslationEdit) -> "EditOut":
        return cls(**{**asdict(edit), "source": edit.source})


class TranslationOut(BaseModel):
    id: str
    english: str
    destination: Destination
    result: str
    created_at: str

    @classmethod
    def of(cls, record: TranslationRecord) -> "TranslationOut":
        return cls(**asdict(record))


class RunRequest(BaseModel):
    inputs: dict[str, str]


class RunOut(BaseModel):
    id: str
    workflow: str
    inputs: dict[str, str]
    status: str
    steps: list[dict]
    result: str | None
    created_at: str

    @classmethod
    def of(cls, record: RunRecord) -> "RunOut":
        return cls(
            id=record.id,
            workflow=record.workflow,
            inputs=record.inputs,
            status=record.status.value,
            steps=record.steps,
            result=record.result,
            created_at=record.created_at,
        )


class ChannelCountOut(BaseModel):
    channel: str
    videos: int


class OverviewOut(BaseModel):
    transcripts: int
    videos: int
    chunks: int
    words: int
    unindexed: int
    embedded: int
    model: str
    sources: dict[str, int]
    languages: dict[str, int]
    channels: list[ChannelCountOut]
    latest: list[VideoOut]
    active_jobs: list[JobOut]
    recent_jobs: list[JobOut]
    runs: list[RunOut]
    workflows: int

    @classmethod
    def of(cls, overview: Overview) -> "OverviewOut":
        return cls(
            transcripts=overview.transcripts,
            videos=overview.indexed.videos,
            chunks=overview.indexed.chunks,
            words=overview.indexed.words,
            unindexed=overview.unindexed,
            embedded=overview.embedded,
            model=overview.model,
            sources=overview.sources,
            languages=overview.languages,
            channels=[ChannelCountOut(channel=name, videos=count) for name, count in overview.channels],
            latest=[VideoOut.of(video) for video in overview.latest],
            active_jobs=[JobOut.of(job) for job in overview.active_jobs],
            recent_jobs=[JobOut.of(job) for job in overview.recent_jobs],
            runs=[RunOut.of(record) for record in overview.runs],
            workflows=overview.workflows,
        )
