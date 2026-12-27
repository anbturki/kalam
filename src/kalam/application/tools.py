from collections.abc import Callable
from dataclasses import dataclass

from kalam.application.ranking import SearchMode
from kalam.application.search import search
from kalam.application.workflows import cover_text, find_phrases
from kalam.ports.chat import ToolSpec
from kalam.ports.embedder import Embedder
from kalam.ports.index import ChunkIndex
from kalam.ports.lexicon import Lexicon
from kalam.ports.vectors import VectorStore

SEARCH_LIMIT = 5
SEARCH_MAX = 10
FIND_LIMIT = 2
SNIPPET_CHARS = 240


@dataclass(frozen=True)
class ToolResult:
    content: object
    summary: str


@dataclass(frozen=True)
class Tool:
    spec: ToolSpec
    run: Callable[[dict], ToolResult]


def corpus_tools(index: ChunkIndex, vectors: VectorStore, embedder: Embedder, lexicon: Lexicon) -> list[Tool]:
    def search_transcripts(arguments: dict) -> ToolResult:
        limit = min(int(arguments.get("limit", SEARCH_LIMIT)), SEARCH_MAX)
        mode = SearchMode(arguments.get("mode", SearchMode.HYBRID.value))
        passages = search(str(arguments["query"]), mode, index, vectors, embedder, limit)
        found = [
            {"title": p.title, "start": int(p.start), "text": p.text[:SNIPPET_CHARS], "url": p.url}
            for p in passages
        ]
        return ToolResult(found, f"{len(found)} passages")

    def find_words(arguments: dict) -> ToolResult:
        found: list[dict] = []
        phrases = [str(phrase) for phrase in arguments["phrases"]]
        find_phrases(lexicon, phrases, FIND_LIMIT, lambda kind, fields: found.append(fields))
        trimmed = [
            {**item, "samples": [{**s, "text": s["text"][:SNIPPET_CHARS]} for s in item["samples"]]}
            for item in found
        ]
        counts = ", ".join(f"{item['phrase']}: {item['total']}" for item in found)
        return ToolResult(trimmed, counts)

    def cover(arguments: dict) -> ToolResult:
        result: list[dict] = []
        cover_text(lexicon, str(arguments["text"]), lambda kind, fields: result.append(fields))
        data = result[0]
        return ToolResult(data, f"{data['ok']}/{data['total']} words seen, {data['missing']} missing")

    return [
        Tool(
            ToolSpec(
                "search_transcripts",
                "Find passages in the speaker's own videos and the reference videos by meaning or keywords. "
                "Use it to see how an idea is phrased in spoken Egyptian.",
                {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Arabic, Egyptian or English words"},
                        "mode": {"type": "string", "enum": [m.value for m in SearchMode]},
                        "limit": {"type": "integer", "description": f"at most {SEARCH_MAX}"},
                    },
                    "required": ["query"],
                },
            ),
            search_transcripts,
        ),
        Tool(
            ToolSpec(
                "find_words",
                "Count how often words or short phrases occur in the speaker's own videos and the "
                "reference videos, with context lines. A word can occur with a different meaning, so read the context.",
                {
                    "type": "object",
                    "properties": {"phrases": {"type": "array", "items": {"type": "string"}}},
                    "required": ["phrases"],
                },
            ),
            find_words,
        ),
        Tool(
            ToolSpec(
                "cover",
                "Check a finished Arabic draft: which words the corpus has (ok), has in another form (near), "
                "or has never used (missing).",
                {
                    "type": "object",
                    "properties": {"text": {"type": "string"}},
                    "required": ["text"],
                },
            ),
            cover,
        ),
    ]
