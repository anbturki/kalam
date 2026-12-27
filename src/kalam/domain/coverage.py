import re
from dataclasses import dataclass
from enum import StrEnum

from kalam.domain.normalize import normalize

DIRECTION_MARKS = re.compile("[\u200f\u2067\u2069]")
ATTACHED_PREFIXES = "وفبلك"
ARTICLE = "ال"
MIN_OK_COUNT = 2
MIN_STEM_LENGTH = 2


class WordStatus(StrEnum):
    OK = "ok"
    NEAR = "near"
    MISSING = "missing"


@dataclass(frozen=True)
class WordCoverage:
    word: str
    status: WordStatus
    count: int


@dataclass(frozen=True)
class Coverage:
    words: tuple[WordCoverage, ...]

    def count(self, status: WordStatus) -> int:
        return sum(1 for word in self.words if word.status is status)

    @property
    def total(self) -> int:
        return len(self.words)


def tokens(draft: str) -> list[str]:
    return normalize(DIRECTION_MARKS.sub("", draft)).split()


def without_prefix(word: str) -> str:
    if len(word) > MIN_STEM_LENGTH and word[0] in ATTACHED_PREFIXES:
        return word[1:]
    return word


def without_article(word: str) -> str:
    if word.startswith(ARTICLE) and len(word) > len(ARTICLE) + 1:
        return word[len(ARTICLE) :]
    return word


def forms(word: str) -> list[str]:
    stripped = without_prefix(word)
    bare = without_article(stripped)
    return list(dict.fromkeys([word, stripped, bare]))


def classify(word: str, counts: dict[str, int], stem_known: dict[str, bool]) -> WordCoverage:
    seen = sum(counts.get(form, 0) for form in forms(word))
    if seen >= MIN_OK_COUNT:
        return WordCoverage(word, WordStatus.OK, seen)
    if any(stem_known.get(form, False) for form in forms(word)):
        return WordCoverage(word, WordStatus.NEAR, seen)
    return WordCoverage(word, WordStatus.MISSING, seen)


def distinct_forms(words: list[str]) -> list[str]:
    return sorted({form for word in words for form in forms(word)})


def word_pattern(word: str) -> str:
    return f"[{ATTACHED_PREFIXES}]?(?:{ARTICLE})?{re.escape(without_article(word))}"


def phrase_body(phrase_key: str) -> str:
    return " ".join(word_pattern(word) for word in phrase_key.split())


def phrase_pattern(phrase_key: str) -> str:
    return "(^| )" + phrase_body(phrase_key) + "( |$)"


def near_pattern(phrase_key: str, near_keys: list[str], window: int) -> str:
    """Phrase occurrences with one of the near words at most `window` words away, on either side."""
    body = phrase_body(phrase_key)
    near = "(?:" + "|".join(phrase_body(key) for key in near_keys) + ")"
    gap = f"(?:[^ ]+ ){{0,{max(window - 1, 0)}}}"
    after = f"(^| ){body}(?= {gap}{near}(?: |$))"
    before = f"(?<=(?:^| ){near} {gap}){body}( |$)"
    return f"(?:{after}|{before})"


FUZZY_LETTERS = {"ا": "[اأإآ]", "ي": "[يى]", "ه": "[هة]"}
MARKS = "[ً-ْـ]*"


def fuzzy_word(word: str) -> str:
    return MARKS.join(FUZZY_LETTERS.get(letter, re.escape(letter)) for letter in word)


def variant_pattern(phrase_key: str) -> str:
    """Matches the phrase in display text under any spelling the search key folds together."""
    body = r"\W+".join(fuzzy_word(without_article(word)) for word in phrase_key.split())
    prefix = f"[{ATTACHED_PREFIXES}]?(?:{fuzzy_word(ARTICLE)})?"
    return rf"(?<!\w)({prefix}{body})(?!\w)"
