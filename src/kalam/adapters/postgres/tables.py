from datetime import datetime

from pgvector.sqlalchemy import HALFVEC
from sqlalchemy import (
    BigInteger,
    Float,
    Computed,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SEARCH_CONFIG = "arabic"
EMBEDDING_DIM = 1024


class Base(DeclarativeBase):
    pass


class VideoRow(Base):
    __tablename__ = "videos"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    channel: Mapped[str] = mapped_column(Text)
    upload_date: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text)
    indexed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ChunkRow(Base):
    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("video_id", "idx"),
        Index("chunks_tsv_idx", "tsv", postgresql_using="gin"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    video_id: Mapped[str] = mapped_column(ForeignKey("videos.id", ondelete="CASCADE"))
    idx: Mapped[int] = mapped_column(Integer)
    start_s: Mapped[float] = mapped_column()
    end_s: Mapped[float] = mapped_column()
    text: Mapped[str] = mapped_column(Text)
    key: Mapped[str] = mapped_column(Text)
    word_count: Mapped[int] = mapped_column(Integer)
    tsv: Mapped[str] = mapped_column(
        TSVECTOR, Computed(f"to_tsvector('{SEARCH_CONFIG}', key)", persisted=True)
    )


class ChunkEmbeddingRow(Base):
    __tablename__ = "chunk_embeddings"
    __table_args__ = (
        Index(
            "chunk_embeddings_hnsw_idx",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "halfvec_cosine_ops"},
        ),
    )

    chunk_id: Mapped[int] = mapped_column(ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True)
    model: Mapped[str] = mapped_column(Text, primary_key=True)
    embedding: Mapped[list[float]] = mapped_column(HALFVEC(EMBEDDING_DIM))


class TranscriptRow(Base):
    __tablename__ = "transcripts"

    video_id: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    channel: Mapped[str] = mapped_column(Text)
    upload_date: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text)
    cues: Mapped[list[dict]] = mapped_column(JSONB)
    collection: Mapped[str] = mapped_column(Text, server_default="reference")


class ChannelTagRow(Base):
    __tablename__ = "channel_tags"

    channel: Mapped[str] = mapped_column(Text, primary_key=True)
    tag: Mapped[str] = mapped_column(Text, primary_key=True)


class SpeakerTurnRow(Base):
    __tablename__ = "speaker_turns"

    video_id: Mapped[str] = mapped_column(
        ForeignKey("transcripts.video_id", ondelete="CASCADE"), primary_key=True
    )
    idx: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_s: Mapped[float] = mapped_column(Float)
    end_s: Mapped[float] = mapped_column(Float)
    label: Mapped[str] = mapped_column(Text)
    name: Mapped[str | None] = mapped_column(Text, nullable=True)


class TermRow(Base):
    __tablename__ = "term_sheet"

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    english: Mapped[str] = mapped_column(Text)
    spoken: Mapped[str] = mapped_column(Text)
    written: Mapped[str] = mapped_column(Text, server_default="")
    gloss: Mapped[str] = mapped_column(Text, server_default="")
    status: Mapped[str] = mapped_column(Text, server_default="draft")
    first_video: Mapped[str | None] = mapped_column(Text, nullable=True)
    avoid: Mapped[list[str]] = mapped_column(JSONB, server_default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WorkflowRow(Base):
    __tablename__ = "workflows"

    name: Mapped[str] = mapped_column(Text, primary_key=True)
    definition: Mapped[dict] = mapped_column(JSONB)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class WorkflowRunRow(Base):
    __tablename__ = "workflow_runs"
    __table_args__ = (Index("workflow_runs_workflow_idx", "workflow", "created_at"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    workflow: Mapped[str] = mapped_column(Text)
    inputs: Mapped[dict] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(Text)
    steps: Mapped[list[dict]] = mapped_column(JSONB, server_default="[]")
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class TranslationRow(Base):
    __tablename__ = "translations"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    english: Mapped[str] = mapped_column(Text)
    destination: Mapped[str] = mapped_column(Text)
    result: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class TranslationEditRow(Base):
    __tablename__ = "translation_edits"
    __table_args__ = (Index("translation_edits_job_idx", "job_id", "created_at"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    job_id: Mapped[str] = mapped_column(Text)
    english: Mapped[str] = mapped_column(Text)
    context: Mapped[str] = mapped_column(Text)
    from_word: Mapped[str] = mapped_column(Text)
    to_word: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(Text)
    before_text: Mapped[str] = mapped_column(Text)
    after_text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class JobRow(Base):
    __tablename__ = "jobs"
    __table_args__ = (Index("jobs_created_idx", "created_at"), Index("jobs_status_idx", "status"))

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    request: Mapped[dict] = mapped_column(JSONB)
    progress: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_count: Mapped[int] = mapped_column(Integer, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class JobEventRow(Base):
    __tablename__ = "job_events"
    __table_args__ = (
        UniqueConstraint("job_id", "seq", name="job_events_job_seq_key"),
        UniqueConstraint("job_id", "step_key", name="job_events_job_step_key"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[str] = mapped_column(Text, ForeignKey("jobs.id", ondelete="CASCADE"))
    seq: Mapped[int] = mapped_column(Integer)
    step_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    data: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlanSeriesRow(Base):
    __tablename__ = "plan_series"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text, unique=True)
    summary: Mapped[str] = mapped_column(Text, server_default="")
    pace: Mapped[str] = mapped_column(Text, server_default="")
    rules: Mapped[list[dict]] = mapped_column(JSONB, server_default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlanPlaylistRow(Base):
    __tablename__ = "plan_playlists"
    __table_args__ = (Index("plan_playlists_series_idx", "series_id", "position"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    series_id: Mapped[str] = mapped_column(Text, ForeignKey("plan_series.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text, server_default="topic")
    position: Mapped[int] = mapped_column(Integer, server_default="0")
    summary: Mapped[str] = mapped_column(Text, server_default="")
    url: Mapped[str] = mapped_column(Text, server_default="")


class PlanEpisodeRow(Base):
    __tablename__ = "plan_episodes"
    __table_args__ = (Index("plan_episodes_playlist_idx", "playlist_id", "position"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    playlist_id: Mapped[str] = mapped_column(Text, ForeignKey("plan_playlists.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, server_default="0")
    level: Mapped[str] = mapped_column(Text, server_default="basics")
    problem: Mapped[str] = mapped_column(Text, server_default="")
    short: Mapped[str] = mapped_column(Text, server_default="")
    status: Mapped[str] = mapped_column(Text, server_default="idea")
    url: Mapped[str] = mapped_column(Text, server_default="")
    notes: Mapped[str] = mapped_column(Text, server_default="")


class PlanSourceRow(Base):
    __tablename__ = "plan_sources"
    __table_args__ = (Index("plan_sources_series_idx", "series_id"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    series_id: Mapped[str] = mapped_column(Text, ForeignKey("plan_series.id", ondelete="CASCADE"))
    playlist_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("plan_playlists.id", ondelete="SET NULL"), nullable=True
    )
    course: Mapped[str] = mapped_column(Text)
    length: Mapped[str] = mapped_column(Text, server_default="")
    lessons: Mapped[str] = mapped_column(Text, server_default="")
    status: Mapped[str] = mapped_column(Text, server_default="used")
    note: Mapped[str] = mapped_column(Text, server_default="")
    url: Mapped[str] = mapped_column(Text, server_default="")


class PlanResourceRow(Base):
    __tablename__ = "plan_resources"
    __table_args__ = (Index("plan_resources_episode_idx", "episode_id", "position"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    episode_id: Mapped[str] = mapped_column(Text, ForeignKey("plan_episodes.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text, server_default="link")
    url: Mapped[str] = mapped_column(Text, server_default="")
    note: Mapped[str] = mapped_column(Text, server_default="")
    data: Mapped[dict] = mapped_column(JSONB, server_default="{}")
    position: Mapped[int] = mapped_column(Integer, server_default="0")


class TeleprompterScriptRow(Base):
    __tablename__ = "teleprompter_scripts"

    slug: Mapped[str] = mapped_column(Text, primary_key=True)
    title: Mapped[str] = mapped_column(Text)
    manifest: Mapped[dict] = mapped_column(JSONB)
    revision: Mapped[int] = mapped_column(Integer, server_default="1")
    episode_id: Mapped[str | None] = mapped_column(
        Text, ForeignKey("plan_episodes.id", ondelete="SET NULL"), nullable=True, unique=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
