import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from kalam.adapters.embedder_factory import WORKERS_AI_EMBEDDERS, make_embedder
from kalam.adapters.embedders import EmbedModel
from kalam.adapters.engine import make_engine
from kalam.adapters.postgres.edits import PostgresEditLog
from kalam.adapters.postgres.index import PostgresChunkIndex
from kalam.adapters.postgres.jobs import PostgresJobStore
from kalam.adapters.postgres.plan import PostgresPlanStore
from kalam.adapters.postgres.speakers import PostgresSpeakerStore
from kalam.adapters.postgres.teleprompter import PostgresScriptStore
from kalam.adapters.postgres.transcripts import PostgresTranscriptStore
from kalam.adapters.postgres.translations import PostgresTranslationHistory
from kalam.adapters.postgres.vectors import PostgresVectorStore
from kalam.adapters.postgres.workflows import PostgresWorkflowStore
from kalam.adapters.preflight import require_ingest_tools
from kalam.adapters.r2_audio import R2AudioStore
from kalam.adapters.whisper_workers_ai import WorkersAiWhisper
from kalam.adapters.workers_ai_llm import WorkersAiLlm
from kalam.adapters.ytdlp import YtDlpMedia
from kalam.application.ingest import Ingest
from kalam.application.plan import PlanService
from kalam.application.teleprompter import TeleprompterService
from kalam.application.translate import TranslateConfig, load_translate_config
from kalam.application.translate_edits import TranslationEdits
from kalam.application.workflow_engine import WorkflowEngine
from kalam.config import database_url, llm_model, workflow_names
from kalam.domain.evaluation import EvalQuery, load_queries
from kalam.domain.jobs import JobKind
from kalam.domain.models import Collection
from kalam.ports.audio import AudioStore
from kalam.ports.chat import ChatClient
from kalam.ports.embedder import Embedder
from kalam.ports.index import ChunkIndex
from kalam.ports.jobs import JobStore
from kalam.ports.lexicon import Lexicon
from kalam.ports.speakers import SpeakerStore
from kalam.ports.store import TranscriptStore
from kalam.ports.transcriber import Transcriber
from kalam.ports.translations import TranslationHistory
from kalam.ports.vectors import VectorStore
from kalam.ports.workflows import WorkflowStore


@dataclass(frozen=True)
class Services:
    index: ChunkIndex
    vectors: VectorStore
    store: TranscriptStore
    embedder_for: Callable[[EmbedModel], Embedder]
    ingest_for: Callable[[bool, bool], Ingest]
    queries: Callable[[], list[EvalQuery]]
    models: tuple[EmbedModel, ...]
    imports_dir: Path
    workflows: WorkflowStore
    engine: WorkflowEngine
    workflows_dir: Path
    transcriber: Callable[[], Transcriber]
    jobs: JobStore
    plan: PlanService
    teleprompter: TeleprompterService
    lexicon: Lexicon | None = None
    speakers: SpeakerStore | None = None
    edits: TranslationEdits | None = None
    history: TranslationHistory | None = None
    chat: ChatClient | None = None
    llm_model: str = ""
    translate_config: TranslateConfig | None = None
    pipeline_lock: threading.RLock = field(default_factory=threading.RLock)
    audio: Callable[[], AudioStore] | None = None


def build_services(data_dir: Path, queries_path: Path, workflows_dir: Path) -> Services:
    store = PostgresTranscriptStore(database_url())
    engine = make_engine()
    media = YtDlpMedia(data_dir / "work")
    plan_store = PostgresPlanStore(database_url())

    def ingest_for(whisper: bool, own: bool) -> Ingest:
        require_ingest_tools()
        collection = Collection.OWN if own else Collection.REFERENCE
        return Ingest(media, store, WorkersAiWhisper() if whisper else None, collection)

    return Services(
        index=PostgresChunkIndex(database_url()),
        vectors=PostgresVectorStore(database_url()),
        store=store,
        embedder_for=lambda model: make_embedder(model, None),
        ingest_for=ingest_for,
        queries=lambda: load_queries(queries_path),
        models=tuple(WORKERS_AI_EMBEDDERS),
        imports_dir=data_dir / "imports",
        workflows=PostgresWorkflowStore(database_url()),
        engine=engine,
        workflows_dir=workflows_dir,
        transcriber=WorkersAiWhisper,
        jobs=PostgresJobStore(database_url()),
        plan=PlanService(plan_store),
        teleprompter=TeleprompterService(PostgresScriptStore(database_url()), plan_store),
        lexicon=engine.lexicon,
        speakers=PostgresSpeakerStore(database_url()),
        edits=TranslationEdits(PostgresEditLog(database_url())),
        history=PostgresTranslationHistory(database_url()),
        chat=WorkersAiLlm(),
        llm_model=llm_model(),
        translate_config=load_translate_config(workflows_dir),
        audio=R2AudioStore if JobKind.TRANSCRIBE in workflow_names() else None,
    )
