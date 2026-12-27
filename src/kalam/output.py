import json
from collections.abc import Callable

from kalam.application.events import EventKind

Fields = dict[str, object]


def scores_table(fields: Fields) -> str:
    lines = [f"{fields['label']}  queries {fields['queries']}", f"{'':14}{'R@5':>7}{'R@10':>7}{'nDCG@10':>9}"]
    for row in fields["rows"]:  # type: ignore[attr-defined]
        lines.append(
            f"{row['name']:14}{row['recall_at_5']:7.3f}{row['recall_at_10']:7.3f}{row['ndcg_at_10']:9.3f}"
        )
    return "\n".join(lines)


def phrase_block(fields: Fields) -> str:
    lines = [f"{fields['phrase']}: {fields['total']} (own {fields['own']}, reference {fields['reference']})"]
    for sample in fields["samples"]:  # type: ignore[attr-defined]
        minutes, seconds = divmod(int(sample["start"]), 60)
        lines.append(
            f"  [{sample['collection']}] {sample['title']} @{minutes}:{seconds:02}  {sample['text'][:140]}"
        )
    return "\n".join(lines)


def coverage_block(fields: Fields) -> str:
    total = int(fields["total"])  # type: ignore[call-overload]
    ok = int(fields["ok"])  # type: ignore[call-overload]
    share = round(100 * ok / total) if total else 0
    lines = [f"ok {ok}/{total} ({share}%), near {fields['near']}, missing {fields['missing']}"]
    if fields["missing_words"]:
        lines.append("  missing: " + " ".join(fields["missing_words"]))  # type: ignore[arg-type]
    if fields["near_words"]:
        lines.append("  near: " + " ".join(fields["near_words"]))  # type: ignore[arg-type]
    return "\n".join(lines)


def step_line(fields: Fields) -> str:
    base = f"[{fields['index']}/{fields['total']}] {fields['step_id']} ({fields['kind']}) {fields['status']}"
    if fields["status"] == "done":
        return f"{base} {fields['seconds']}s"
    if fields["status"] == "failed":
        return f"{base}: {fields['error']}"
    return base


def passage_place(fields: Fields) -> str:
    """Your own files have no web address, so say when in the recording it is."""
    minutes, seconds = divmod(int(fields["start"]), 60)  # type: ignore[call-overload]
    return str(fields["url"] or f"at {minutes}:{seconds:02}")


def check_line(fields: Fields) -> str:
    failed = "none" if fields.get("optional") else "FAIL"
    return f"{'ok  ' if fields['ok'] else failed} {fields['name']:15} {fields['detail']}"


HUMAN: dict[EventKind, Callable[[Fields], str]] = {
    EventKind.LISTING: lambda f: f"listing {f['url']} ...",
    EventKind.LISTED: lambda f: f"{f['channel'] or f['title']}: {f['count']} videos",
    EventKind.FETCHING: lambda f: (
        f"[{f['index']}/{f['total']}] {f['stage']} {f['video_id']}"
        + (f" {f['percent']}%" if f.get("percent") is not None else "")
    ),
    EventKind.VIDEO: lambda f: (
        f"{f['outcome']:12} {f['source'] or '-':8} {f['video_id']}  {f['title']}"
        + (f"  ({f['error']})" if f.get("error") else "")
    ),
    EventKind.PASSAGE: lambda f: f"{f['rank']:2}. {f['title']}\n    {passage_place(f)}\n    {f['text']}",
    EventKind.STATS: lambda f: (
        f"transcripts {f['transcripts']}  videos {f['videos']}  chunks {f['chunks']}  words {f['words']}"
    ),
    EventKind.INDEXING: lambda f: f"indexing {f['done']}/{f['total']} transcripts",
    EventKind.EMBEDDING: lambda f: f"embedding {f['done']}/{f['total']} chunks",
    EventKind.INDEXED: lambda f: f"indexed {f['transcripts']} transcripts",
    EventKind.EMBEDDED: lambda f: f"{f['model']}: {f['chunks']} new chunks, {f['seconds']}s",
    EventKind.SCORES: scores_table,
    EventKind.LIBRARY_VIDEO: lambda f: (
        f"{f['video_id']}  {f['source']:8} {f['chunks']:5} chunks  {f['title']}"
    ),
    EventKind.PHRASE: phrase_block,
    EventKind.COVERAGE: coverage_block,
    EventKind.TERM: lambda f: f"{f['count']:5} {f['term']}",
    EventKind.RUN: lambda f: f"run {f['run_id']} ({f['workflow']})",
    EventKind.STEP: step_line,
    EventKind.TOOL: lambda f: f"tool {f['name']}: {f['summary']}",
    EventKind.RESULT: lambda f: f"\n{f['result']}",
    EventKind.CHECK: check_line,
    EventKind.ERROR: lambda f: f"error: {f['message']}",
}


class Output:
    def __init__(self, as_json: bool) -> None:
        self.as_json = as_json

    def emit(self, kind: EventKind, fields: Fields) -> None:
        if self.as_json:
            print(json.dumps({"event": kind.value, **fields}, ensure_ascii=False), flush=True)
        else:
            print(HUMAN[kind](fields), flush=True)

    def text(self, value: str) -> None:
        print(value, end="", flush=True)
