import re
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum

from kalam.domain.coverage import phrase_pattern
from kalam.domain.normalize import normalize
from kalam.domain.terms import Term

MAX_CONNECTOR_USES = 2

MSA_FORMS = {
    "الذي": "اللي",
    "التي": "اللي",
    "الذين": "اللي",
    "هذا": "ده",
    "هذه": "دي",
    "هؤلاء": "دول",
    "سوف": "هـ",
    "لماذا": "ليه",
    "كيف": "ازاي",
    "ماذا": "ايه",
    "الان": "دلوقتي",
    "ايضا": "كمان",
    "لكن": "بس",
    "فقط": "بس",
    "جدا": "اوي",
    "كثيرا": "كتير",
    "نحن": "احنا",
    "لدي": "عندي",
}

CONNECTORS = ("وبعدين", "طب", "بس", "يعني", "كمان", "عشان كده", "علشان كده", "بالتالي", "يبقى", "اللي هو")


class LintIssue(StrEnum):
    UNKNOWN_WORD = "unknown-word"
    UNSEEN_PHRASE = "unseen-phrase"
    MSA_FORM = "msa-form"
    CONNECTOR_REPEATED = "connector-repeated"
    TERM_CONFLICT = "term-conflict"


@dataclass(frozen=True)
class Finding:
    line: int
    issue: LintIssue
    text: str
    evidence: str
    suggestion: str


def script_lines(script: str) -> list[tuple[int, str]]:
    return [(number, line) for number, line in enumerate(script.splitlines(), start=1) if line.strip()]


def contains(line: str, phrase: str) -> bool:
    key = normalize(phrase)
    return bool(key) and re.search(phrase_pattern(key), normalize(line)) is not None


def count_phrase(line: str, phrase: str) -> int:
    words, wanted = normalize(line).split(), normalize(phrase).split()
    size = len(wanted)
    return sum(words[start : start + size] == wanted for start in range(len(words) - size + 1))


def msa_forms_in(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for number, line in lines:
        for form in normalize(line).split():
            if form in MSA_FORMS:
                found.append((number, form))
    return found


def repeated_connectors(lines: list[tuple[int, str]], max_uses: int = MAX_CONNECTOR_USES) -> list[Finding]:
    seen: Counter[str] = Counter()
    findings: list[Finding] = []
    for number, line in lines:
        for connector in CONNECTORS:
            uses = count_phrase(line, connector)
            for _ in range(uses):
                seen[connector] += 1
                if seen[connector] > max_uses:
                    findings.append(
                        Finding(
                            number,
                            LintIssue.CONNECTOR_REPEATED,
                            connector,
                            f"{seen[connector]} uses in this script (limit {max_uses})",
                            "vary the connector or cut it",
                        )
                    )
    return findings


def term_conflicts(lines: list[tuple[int, str]], terms: list[Term]) -> list[Finding]:
    findings: list[Finding] = []
    for term in terms:
        for number, line in lines:
            for wording in term.avoid:
                if contains(line, wording):
                    findings.append(
                        Finding(
                            number,
                            LintIssue.TERM_CONFLICT,
                            wording,
                            f"term sheet ({term.status.value}): {term.english} is said «{term.spoken}»",
                            term.spoken,
                        )
                    )
    return findings
