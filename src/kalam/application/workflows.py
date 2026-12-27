import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from kalam.application.benchmark import run_benchmark
from kalam.application.embedding import embed_pending
from kalam.application.events import Emit, EventKind
from kalam.application.indexing import OnIndexed, ignore_indexed, index_all
from kalam.application.ingest import Ingest, IngestResult, Outcome, Stage
from kalam.application.jobs import JobCancelledError
from kalam.application.progress import OnProgress
from kalam.application.ranking import SearchMode
from kalam.domain.coverage import Coverage, WordStatus, classify, distinct_forms, tokens
from kalam.domain.latin import is_term
from kalam.domain.evaluation import EvalQuery
from kalam.domain.models import (
    Collection,
    CorpusScope,
    ListedVideo,
    Passage,
    Sense,
    per_thousand_words,
)
from kalam.ports.embedder import Embedder
from kalam.ports.index import ChunkIndex
from kalam.ports.lexicon import Lexicon
from kalam.ports.media import MediaError
from kalam.ports.store import TranscriptStore
from kalam.ports.vectors import VectorStore

MAX_FAILURES_IN_A_ROW = 5
PERCENT_STEP = 10


class IngestAbortedError(RuntimeError):
    pass


def add_videos(ingest: Ingest, urls: list[str], language: str, emit: Emit, concurrency: int = 1) -> None:
    for url in urls:
        emit(EventKind.LISTING, {"url": url})
        try:
            listing = ingest.listing(url)
        except MediaError as error:
            emit(EventKind.ERROR, {"message": str(error)})
            continue
        total = len(listing.videos)
        stored = ingest.store.stored_among([v.id for v in listing.videos])
        emit(
            EventKind.LISTED,
            {
                "url": listing.url,
                "title": listing.title,
                "channel": listing.channel,
                "handle": listing.handle,
                "count": total,
                "stored": sorted(stored),
                "videos": [
                    {"id": v.id, "title": v.title, "duration": v.duration, "views": v.views}
                    for v in listing.videos
                ],
            },
        )
        run_videos(ingest, listing.videos, stored, language, emit, concurrency, total)


class AddRun:
    def __init__(self, emit: Emit, total: int) -> None:
        self.emit = emit
        self.total = total
        self.gate = threading.Lock()
        self.failures = 0
        self.stopped = False
        self.abort_message: str | None = None

    def say(self, kind: EventKind, fields: dict[str, object]) -> None:
        with self.gate:
            self.emit(kind, fields)

    def finish(self, position: int, fields: dict[str, object], result: IngestResult) -> None:
        with self.gate:
            self.emit(EventKind.VIDEO, fields)
            self.failures = self.failures + 1 if result.outcome is Outcome.FAILED else 0
            if self.failures >= MAX_FAILURES_IN_A_ROW and self.abort_message is None:
                self.abort_message = (
                    f"stopped after {self.failures} failures in a row at video {position} "
                    f"of {self.total}: {result.error}"
                )
                self.stopped = True
                self.emit(EventKind.ERROR, {"message": self.abort_message})


def worth_reporting(last: dict[Stage, int], stage: Stage, percent: int) -> bool:
    previous = last.get(stage)
    if previous is not None and percent < 100 and percent - previous < PERCENT_STEP:
        return False
    last[stage] = percent
    return True


def run_videos(
    ingest: Ingest,
    videos: tuple[ListedVideo, ...],
    stored: set[str],
    language: str,
    emit: Emit,
    concurrency: int,
    total: int,
) -> None:
    run = AddRun(emit, total)

    def work(position: int, listed: ListedVideo) -> None:
        if run.stopped:
            return
        progress = {"video_id": listed.id, "index": position, "total": total}

        last: dict[Stage, int] = {}

        def on_stage(stage: Stage, percent: int | None = None) -> None:
            if percent is not None and not worth_reporting(last, stage, percent):
                return
            run.say(EventKind.FETCHING, {**progress, "stage": stage.value, "percent": percent})

        try:
            try:
                result = ingest.add_one(listed.id, language, on_stage)
            except JobCancelledError:
                raise
            except Exception as error:  # noqa: BLE001
                result = IngestResult(listed.id, listed.title, Outcome.FAILED, error=str(error))
            fields = {
                **progress,
                "outcome": result.outcome.value,
                "source": result.source.value if result.source else None,
                "title": listed.title,
                "error": result.error,
            }
            run.finish(position, fields, result)
        except BaseException:
            run.stopped = True
            raise

    todo = [(position, video) for position, video in enumerate(videos, start=1) if video.id not in stored]
    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as pool:
        futures = [pool.submit(work, position, video) for position, video in todo]
    for future in futures:
        future.result()
    if run.abort_message:
        raise IngestAbortedError(run.abort_message)


def progress_emitter(kind: EventKind, emit: Emit) -> OnProgress:
    def on_progress(done: int, total: int) -> None:
        emit(kind, {"done": done, "total": total})

    return on_progress


def index_videos(
    store: TranscriptStore,
    index: ChunkIndex,
    emit: Emit,
    force: bool = False,
    on_indexed: OnIndexed = ignore_indexed,
) -> None:
    count = index_all(store, index, force, progress_emitter(EventKind.INDEXING, emit), on_indexed)
    emit(EventKind.INDEXED, {"transcripts": count})


def embed_chunks(vectors: VectorStore, embedder: Embedder, emit: Emit) -> None:
    started = time.monotonic()
    count = embed_pending(vectors, embedder, progress_emitter(EventKind.EMBEDDING, emit))
    emit(
        EventKind.EMBEDDED,
        {"model": embedder.tag, "chunks": count, "seconds": round(time.monotonic() - started)},
    )


def emit_passages(passages: list[Passage], emit: Emit) -> None:
    for rank, passage in enumerate(passages, start=1):
        emit(
            EventKind.PASSAGE,
            {
                "rank": rank,
                "video_id": passage.video_id,
                "title": passage.title,
                "start": passage.start,
                "end": passage.end,
                "text": passage.text,
                "url": passage.url,
            },
        )


def emit_library(index: ChunkIndex, emit: Emit) -> None:
    for video in index.videos():
        emit(
            EventKind.LIBRARY_VIDEO,
            {
                "video_id": video.id,
                "title": video.title,
                "channel": video.channel,
                "upload_date": video.upload_date,
                "source": video.source,
                "language": video.language,
                "chunks": video.chunks,
                "words": video.words,
            },
        )


def emit_stats(store: TranscriptStore, index: ChunkIndex, emit: Emit) -> None:
    stats = index.stats()
    emit(
        EventKind.STATS,
        {
            "transcripts": len(store.ids()),
            "videos": stats.videos,
            "chunks": stats.chunks,
            "words": stats.words,
        },
    )


def evaluate(
    queries: list[EvalQuery],
    mode: SearchMode,
    index: ChunkIndex,
    vectors: VectorStore | None,
    embedder: Embedder | None,
    emit: Emit,
) -> None:
    chunks = {chunk.id: chunk for chunk in index.all_chunks()}
    report = run_benchmark(queries, mode, index, chunks, embedder, vectors)
    label = f"{mode.value} {embedder.tag}" if embedder else mode.value
    rows = [("all", report.overall)] + sorted((kind.value, scores) for kind, scores in report.by_kind.items())
    emit(
        EventKind.SCORES,
        {
            "label": label,
            "queries": len(queries),
            "rows": [
                {
                    "name": name,
                    "recall_at_5": scores.recall_at_5,
                    "recall_at_10": scores.recall_at_10,
                    "ndcg_at_10": scores.ndcg_at_10,
                }
                for name, scores in rows
            ],
        },
    )


def remove_video(store: TranscriptStore, index: ChunkIndex, video_id: str, emit: Emit) -> None:
    title = store.load(video_id).title if store.has(video_id) else video_id
    index.delete(video_id)
    store.delete(video_id)
    emit(
        EventKind.VIDEO,
        {"outcome": Outcome.REMOVED.value, "source": None, "video_id": video_id, "title": title},
    )


def copy_transcripts(source: TranscriptStore, target: TranscriptStore, emit: Emit) -> None:
    for video_id in source.ids():
        transcript = source.load(video_id)
        outcome = Outcome.SKIPPED if target.has(video_id) else Outcome.STORED
        if outcome is Outcome.STORED:
            target.save(transcript)
        emit(
            EventKind.VIDEO,
            {
                "outcome": outcome.value,
                "source": transcript.source.value,
                "video_id": video_id,
                "title": transcript.title,
            },
        )


def find_phrases(
    lexicon: Lexicon,
    phrases: list[str],
    limit: int,
    emit: Emit,
    scope: CorpusScope = CorpusScope(),
    sense: Sense = Sense(),
) -> None:
    for phrase in phrases:
        hits = lexicon.phrase_hits(phrase, limit, scope, sense)
        samples = [
            {
                "video_id": sample.video_id,
                "title": sample.title,
                "start": sample.start,
                "text": sample.text,
                "collection": sample.collection.value,
                "source": sample.source,
            }
            for sample in hits.samples
        ]
        words = hits.words
        by_collection = {Collection.OWN.value: hits.own, Collection.REFERENCE.value: hits.reference}
        rates = {name: per_thousand_words(count, words.get(name, 0)) for name, count in by_collection.items()}
        rates["total"] = per_thousand_words(hits.total, sum(words.values()))
        emit(
            EventKind.PHRASE,
            {
                "phrase": phrase,
                "total": hits.total,
                "own": hits.own,
                "reference": hits.reference,
                "videos": hits.spread.videos,
                "channels": hits.spread.channels,
                "top_channels": [
                    {"channel": top.channel, "hits": top.hits, "videos": top.videos}
                    for top in hits.spread.top_channels
                ],
                "by_source": hits.spread.by_source,
                "words": words,
                "per_1000_words": rates,
                "variants": [{"form": variant.form, "hits": variant.hits} for variant in hits.variants],
                "samples": samples,
            },
        )


def cover_text(lexicon: Lexicon, draft: str, emit: Emit) -> Coverage:
    words = tokens(draft)
    forms = distinct_forms(words)
    counts = lexicon.word_counts(forms)
    stems = lexicon.stem_known(forms)
    coverage = Coverage(tuple(classify(word, counts, stems) for word in words))
    emit(
        EventKind.COVERAGE,
        {
            "total": coverage.total,
            "ok": coverage.count(WordStatus.OK),
            "near": coverage.count(WordStatus.NEAR),
            "missing": coverage.count(WordStatus.MISSING),
            "near_words": sorted({w.word for w in coverage.words if w.status is WordStatus.NEAR}),
            "missing_words": sorted({w.word for w in coverage.words if w.status is WordStatus.MISSING}),
            "words": [{"word": w.word, "status": w.status.value, "count": w.count} for w in coverage.words],
        },
    )
    return coverage


SPEECH_LANGUAGE = "ar"


def emit_latin_terms(
    lexicon: Lexicon,
    min_count: int,
    emit: Emit,
    min_videos: int = 1,
    scope: CorpusScope = CorpusScope(),
) -> None:
    chosen = scope if scope.languages else replace(scope, languages=(SPEECH_LANGUAGE,))
    for term, count, videos in lexicon.latin_terms(min_count, min_videos, chosen):
        if is_term(term):
            emit(EventKind.TERM, {"term": term, "count": count, "videos": videos})
