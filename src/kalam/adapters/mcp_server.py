from collections.abc import Sequence
from dataclasses import asdict
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from starlette.types import ASGIApp

from kalam.adapters.http.access import AccessPasswordMiddleware
from kalam.adapters.http.hosts import KnownHostsMiddleware
from kalam.adapters.mcp_plan import register_plan_tools
from kalam.application.context import sentences_around
from kalam.application.export import ExportFormat, export
from kalam.application.plan import PlanService
from kalam.application.ranking import SearchMode
from kalam.application.search import search, similar
from kalam.application.lint import lint_script as run_lint
from kalam.application.pace import DEFAULT_VIDEOS, pace_report
from kalam.application.recording import compare_recording
from kalam.application.speakers import name_speakers
from kalam.application.speakers import detect_speakers as run_detect_speakers
from kalam.application.transitions import mine_transitions
from kalam.application.workflows import cover_text, emit_latin_terms, find_phrases
from kalam.domain.normalize import normalize
from kalam.domain.terms import Term, TermStatus
from kalam.domain.transitions import DEFAULT_MAX_WORDS, DEFAULT_MIN_COUNT, DEFAULT_MIN_WORDS, DEFAULT_TOP
from kalam.domain.lint import MAX_CONNECTOR_USES
from kalam.domain.models import DEFAULT_WINDOW, Collection, CorpusScope, Passage, Sense, TranscriptSource
from kalam.ports.channel_tags import ChannelTags
from kalam.ports.embedder import Embedder
from kalam.ports.index import ChunkIndex
from kalam.ports.lexicon import Lexicon
from kalam.ports.pace import PaceSource
from kalam.ports.speakers import SpeakerStore
from kalam.ports.store import TranscriptStore
from kalam.ports.term_sheet import TermSheet
from kalam.ports.vectors import VectorStore

SERVER_NAME = "kalam"
DEFAULT_LIMIT = 10
FIND_LIMIT = 3
LATIN_MIN = 2
LATIN_MIN_VIDEOS = 2
MAX_LIMIT = 50
MAX_CONTEXT = 5
MAX_TOP = 500
MAX_PHRASE_WORDS = 10
MAX_WINDOW = 200

Limit = Annotated[int, Field(ge=1, le=MAX_LIMIT)]
Context = Annotated[int, Field(ge=0, le=MAX_CONTEXT)]
Top = Annotated[int, Field(ge=1, le=MAX_TOP)]
PhraseWords = Annotated[int, Field(ge=1, le=MAX_PHRASE_WORDS)]
Window = Annotated[int, Field(ge=1, le=MAX_WINDOW)]


def scope_of(
    channels: list[str] | None,
    collection: Collection | None,
    tags: list[str] | None,
    sources: list[TranscriptSource] | None,
    speakers_only: list[str] | None,
) -> CorpusScope:
    return CorpusScope(
        tuple(channels or ()),
        collection,
        tuple(tags or ()),
        tuple(sources or ()),
        speakers=tuple(speakers_only or ()),
    )


def term_dict(term: Term) -> dict:
    return {**asdict(term), "status": term.status.value, "avoid": list(term.avoid)}


def as_dict(passage: Passage) -> dict:
    return {**asdict(passage), "url": passage.url}


def build_server(
    index: ChunkIndex,
    vectors: VectorStore,
    embedder: Embedder,
    store: TranscriptStore,
    lexicon: Lexicon,
    plan: PlanService,
    channel_tags: ChannelTags,
    term_sheet: TermSheet,
    pace: PaceSource,
    speakers: SpeakerStore,
) -> MCPServer:
    server = MCPServer(SERVER_NAME)
    register_plan_tools(server, plan)

    @server.tool()
    def search_transcripts(
        query: str,
        mode: SearchMode = SearchMode.HYBRID,
        limit: Limit = DEFAULT_LIMIT,
        context: Context = 0,
        channels: list[str] | None = None,
        collection: Collection | None = None,
        tags: list[str] | None = None,
        sources: list[TranscriptSource] | None = None,
        speakers_only: list[str] | None = None,
    ) -> list[dict]:
        """Find transcript passages by meaning or keywords. Works across Arabic, Egyptian and English.
        Set context=N (at most 5) to also get the N sentences before and after each passage.
        Narrow it by channel names, collection, channel tags (all must match), caption source, or
        speakers_only=["guest"] (see detect_speakers and set_speakers). Filters apply after ranking, so a
        narrow filter may return fewer than limit passages."""
        scope = scope_of(channels, collection, tags, sources, speakers_only)
        passages = search(query, mode, index, vectors, embedder, limit, scope)
        if context <= 0:
            return [as_dict(p) for p in passages]
        return [
            {**as_dict(p), **sentences_around(index, p.video_id, p.start, p.text, context)} for p in passages
        ]

    @server.tool()
    def similar_passages(
        video_id: str,
        second: float,
        limit: Limit = DEFAULT_LIMIT,
        channels: list[str] | None = None,
        collection: Collection | None = None,
        tags: list[str] | None = None,
        sources: list[TranscriptSource] | None = None,
        speakers_only: list[str] | None = None,
    ) -> list[dict]:
        """Passages elsewhere in the corpus that are close in meaning to the passage at this second of a video.
        Takes the same filters as search_transcripts."""
        scope = scope_of(channels, collection, tags, sources, speakers_only)
        return [as_dict(p) for p in similar(video_id, second, index, vectors, embedder.tag, limit, scope)]

    @server.tool()
    def get_transcript(video_id: str, format: ExportFormat = ExportFormat.MARKDOWN) -> str:
        """Full transcript of one video as markdown with timestamps, or as SRT."""
        return export(store.load(video_id), format)

    @server.tool()
    def find_words(
        phrases: list[str],
        limit: Limit = FIND_LIMIT,
        channels: list[str] | None = None,
        collection: Collection | None = None,
        tags: list[str] | None = None,
        sources: list[TranscriptSource] | None = None,
        near: list[str] | None = None,
        window: Window = DEFAULT_WINDOW,
        context: Context = 0,
        speakers_only: list[str] | None = None,
    ) -> list[dict]:
        """Where words or short phrases occur in the corpus: hits, distinct videos and channels, top channels,
        hits per 1000 words, caption source split, spelling split, plus context lines.
        Narrow it by channel names, collection (own or reference), channel tags (all must match) or caption
        source (manual, auto, whisper). Pass near=[words] to count a phrase only when one of those words is
        within `window` words of it, to separate senses; spelling split is skipped then.
        Set context=N (at most 5) to add the N sentences before and after the sentence of each sample.
        Set speakers_only=["guest"] to count only passages mainly said by that speaker (see set_speakers)."""
        scope = scope_of(channels, collection, tags, sources, speakers_only)
        found: list[dict] = []
        find_phrases(
            lexicon,
            phrases,
            limit,
            lambda kind, fields: found.append(fields),
            scope,
            Sense(tuple(near or ()), window),
        )
        if context > 0:
            for item in found:
                key = normalize(str(item["phrase"]))
                for sample in item["samples"]:
                    sample.update(
                        sentences_around(
                            index, sample["video_id"], sample["start"], sample["text"], context, key
                        )
                    )
        return found

    @server.tool()
    def transition_miner(
        channels: list[str] | None = None,
        collection: Collection | None = None,
        tags: list[str] | None = None,
        sources: list[TranscriptSource] | None = None,
        min_words: PhraseWords = DEFAULT_MIN_WORDS,
        max_words: PhraseWords = DEFAULT_MAX_WORDS,
        top: Top = DEFAULT_TOP,
        min_count: int = DEFAULT_MIN_COUNT,
    ) -> dict[str, list[dict]]:
        """Most common sentence openers (first min_words to max_words words) per collection, each with a real
        example and the sentence before and after it. Needs punctuated captions, so it reads manual captions
        unless you pass sources; auto captions have no sentence breaks and give noisy openers."""
        scope = CorpusScope(tuple(channels or ()), collection, tuple(tags or ()), tuple(sources or ()))
        return mine_transitions(lexicon, scope, min_words, max_words, top, min_count)

    @server.tool()
    def lint_script(script: str, max_connector_uses: int = MAX_CONNECTOR_USES) -> list[dict]:
        """Check a whole script, one issue per row with line number, issue, text, evidence and suggestion.
        Flags words with 0 corpus hits, two-word phrases with 0 hits, MSA forms (الذي، هذا، سوف) with the
        colloquial form and both counts, connectors used more than max_connector_uses times, and wordings the
        term sheet says to avoid."""
        return [
            {
                "line": finding.line,
                "issue": finding.issue.value,
                "text": finding.text,
                "evidence": finding.evidence,
                "suggestion": finding.suggestion,
            }
            for finding in run_lint(script, lexicon, term_sheet, max_connector_uses)
        ]

    @server.tool()
    def speaking_pace(
        channels: list[str] | None = None,
        collection: Collection | None = None,
        tags: list[str] | None = None,
        sources: list[TranscriptSource] | None = None,
        videos: Limit = DEFAULT_VIDEOS,
    ) -> dict:
        """Words per minute and pause length per channel and per video, from caption timing. words_per_minute
        divides by time with speech on screen, words_per_minute_overall by the whole video. Pauses are gaps of
        0.25 s or more between captions. Timing is rough for auto and manual captions; Whisper timing is best."""
        scope = CorpusScope(tuple(channels or ()), collection, tuple(tags or ()), tuple(sources or ()))
        return pace_report(pace, scope, videos)

    @server.tool()
    def script_vs_recording(video_id: str, script: str) -> dict:
        """Compare a script with the captions of its recording. Each row is a script line and what the captions
        heard instead (heard-as), script words never heard (not-heard), or words said that are not in the script
        (added), with the second it happened. Use it to find mishearings like LLM heard as اللم."""
        result = compare_recording(store, video_id, script)
        return {
            "match_percent": result.match_percent,
            "differences": [
                {"line": d.line, "kind": d.kind.value, "script": d.script, "heard": d.heard, "at": d.at}
                for d in result.differences
            ],
        }

    @server.tool()
    def save_term(
        english: str,
        spoken: str,
        written: str = "",
        gloss: str = "",
        status: TermStatus = TermStatus.DRAFT,
        first_video: str | None = None,
        avoid: list[str] | None = None,
    ) -> dict:
        """Create or update a decided term: the English term, how it is spoken in Egyptian, how it is written,
        the first-use gloss, draft or locked status, the first video it appears in, and wordings to avoid
        (for example avoid=["طلب"] for the term request). The script linter checks scripts against this sheet."""
        term = Term(english, spoken, written, gloss, status, first_video, tuple(avoid or ()))
        term_sheet.save(term)
        return term_dict(term)

    @server.tool()
    def list_terms(status: TermStatus | None = None) -> list[dict]:
        """Every term on the term sheet, optionally only draft or only locked ones."""
        return [term_dict(term) for term in term_sheet.all() if status is None or term.status is status]

    @server.tool()
    def delete_term(english: str) -> bool:
        """Remove a term from the term sheet. Returns whether it existed."""
        return term_sheet.delete(english)

    @server.tool()
    def detect_speakers() -> dict[str, int]:
        """Find speaker turns in every video whose auto captions carry >> speaker-change markers and store
        them. Speakers are labelled A and B by alternation, which is right for two-person conversations and
        wrong when three or more people talk. Returns video id to turn count. Re-running keeps the names."""
        return run_detect_speakers(store, speakers)

    @server.tool()
    def set_speakers(video_id: str, names: dict[str, str]) -> dict[str, str]:
        """Name the speakers of one video, for example {"A": "host", "B": "guest"}. Then pass the name in
        speakers_only to find_words or search_transcripts."""
        return name_speakers(speakers, video_id, names)

    @server.tool()
    def list_speakers(video_id: str) -> list[dict]:
        """The speaker turns of one video with start, end, label and name."""
        return [
            {"index": t.index, "start": t.start, "end": t.end, "label": t.label, "name": t.name}
            for t in speakers.turns(video_id)
        ]

    @server.tool()
    def tag_channel(channel: str, tags: list[str]) -> dict:
        """Replace the tags of a channel (for example tech, scripted, unscripted). Tags filter find_words."""
        channel_tags.set_tags(channel, tags)
        return {"channel": channel, "tags": sorted(set(tags))}

    @server.tool()
    def list_channel_tags() -> dict[str, list[str]]:
        """Every tagged channel with its tags."""
        return channel_tags.all()

    @server.tool()
    def cover(text: str) -> dict:
        """Which words of a draft the corpus has: ok (seen twice or more), near (another form seen), missing."""
        result: list[dict] = []
        cover_text(lexicon, text, lambda kind, fields: result.append(fields))
        return result[0]

    @server.tool()
    def latin_terms(
        min_count: int = LATIN_MIN,
        min_videos: int = LATIN_MIN_VIDEOS,
        channels: list[str] | None = None,
        collection: Collection | None = None,
        tags: list[str] | None = None,
        languages: list[str] | None = None,
    ) -> list[dict]:
        """English terms Egyptian speakers use inside Arabic speech, with counts and distinct videos.
        Reads only videos spoken in Arabic (change with languages), skips English stopwords and runs of three
        or more English words in a row (quoted English), and needs min_videos different videos."""
        scope = CorpusScope(
            tuple(channels or ()), collection, tuple(tags or ()), languages=tuple(languages or ())
        )
        terms: list[dict] = []
        emit_latin_terms(lexicon, min_count, lambda kind, fields: terms.append(fields), min_videos, scope)
        return terms

    return server


def mcp_http_app(
    server: MCPServer, hosts: Sequence[str], password: str | None, local_only: bool = False
) -> ASGIApp:
    app = server.streamable_http_app(transport_security=mcp_security(hosts))
    guarded = AccessPasswordMiddleware(app, password) if password else app
    return KnownHostsMiddleware(guarded, hosts, local_only)


def mcp_security(hosts: Sequence[str]) -> TransportSecuritySettings:
    names = [f"[{host}]" if ":" in host else host for host in hosts]
    allowed = [entry for name in names for entry in (name, f"{name}:*")]
    origins = [f"{scheme}://{entry}" for scheme in ("http", "https") for entry in allowed]
    return TransportSecuritySettings(allowed_hosts=allowed, allowed_origins=origins)
