from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import StrEnum

from kalam.domain.chunk import TimedWord
from kalam.domain.normalize import normalize


class DiffKind(StrEnum):
    HEARD_AS = "heard-as"
    NOT_HEARD = "not-heard"
    ADDED = "added"


@dataclass(frozen=True)
class Difference:
    line: int
    kind: DiffKind
    script: str
    heard: str
    at: float | None


@dataclass(frozen=True)
class Token:
    key: str
    shown: str
    line: int
    at: float | None


@dataclass(frozen=True)
class ScriptDiff:
    match_percent: float
    differences: tuple[Difference, ...]


def script_tokens(script: str) -> list[Token]:
    tokens: list[Token] = []
    for number, line in enumerate(script.splitlines(), start=1):
        for word in line.split():
            tokens += [Token(key, word, number, None) for key in normalize(word).split()]
    return tokens


def heard_tokens(words: list[TimedWord]) -> list[Token]:
    return [Token(key, word.text, 0, word.start) for word in words for key in normalize(word.text).split()]


def compare_script(script: str, heard: list[TimedWord]) -> ScriptDiff:
    wanted, spoken = script_tokens(script), heard_tokens(heard)
    matcher = SequenceMatcher(None, [t.key for t in wanted], [t.key for t in spoken], autojunk=False)
    found: list[Difference] = []
    for tag, w1, w2, s1, s2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        said = " ".join(t.shown for t in spoken[s1:s2])
        at = spoken[s1].at if s1 < len(spoken) else None
        if tag == "insert":
            line = wanted[w1 - 1].line if w1 > 0 else 1
            found.append(Difference(line, DiffKind.ADDED, "", said, at))
            continue
        kind = DiffKind.HEARD_AS if tag == "replace" else DiffKind.NOT_HEARD
        for line in sorted({t.line for t in wanted[w1:w2]}):
            on_line = " ".join(t.shown for t in wanted[w1:w2] if t.line == line)
            found.append(Difference(line, kind, on_line, said, at))
    return ScriptDiff(round(100 * matcher.ratio(), 1), tuple(found))
