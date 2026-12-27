from kalam.domain.coverage import WordStatus, classify, distinct_forms, tokens
from kalam.domain.lint import (
    MAX_CONNECTOR_USES,
    MSA_FORMS,
    Finding,
    LintIssue,
    msa_forms_in,
    repeated_connectors,
    script_lines,
    term_conflicts,
)
from kalam.domain.normalize import normalize
from kalam.ports.lexicon import Lexicon
from kalam.ports.term_sheet import TermSheet


def lint_script(
    script: str, lexicon: Lexicon, term_sheet: TermSheet, max_connector_uses: int = MAX_CONNECTOR_USES
) -> list[Finding]:
    lines = script_lines(script)
    findings = (
        unknown_words(lines, lexicon)
        + unseen_phrases(lines, lexicon)
        + msa_findings(lines, lexicon)
        + repeated_connectors(lines, max_connector_uses)
        + term_conflicts(lines, term_sheet.all())
    )
    return sorted(findings, key=lambda finding: (finding.line, finding.issue.value, finding.text))


def unknown_words(lines: list[tuple[int, str]], lexicon: Lexicon) -> list[Finding]:
    words = sorted({word for _, line in lines for word in tokens(line)})
    forms = distinct_forms(words)
    counts, stems = lexicon.word_counts(forms), lexicon.stem_known(forms)
    missing = {word for word in words if classify(word, counts, stems).status is WordStatus.MISSING}
    return [
        Finding(number, LintIssue.UNKNOWN_WORD, word, "0 hits in the corpus", "")
        for number, line in lines
        for word in tokens(line)
        if word in missing
    ]


def unseen_phrases(lines: list[tuple[int, str]], lexicon: Lexicon) -> list[Finding]:
    pairs = {
        (number, " ".join(pair))
        for number, line in lines
        for pair in zip(tokens(line), tokens(line)[1:], strict=False)
    }
    counts = lexicon.phrase_counts(sorted({phrase for _, phrase in pairs}))
    return [
        Finding(number, LintIssue.UNSEEN_PHRASE, phrase, "0 hits in the corpus", "")
        for number, phrase in sorted(pairs)
        if counts.get(phrase, 0) == 0
    ]


def msa_findings(lines: list[tuple[int, str]], lexicon: Lexicon) -> list[Finding]:
    found = msa_forms_in(lines)
    if not found:
        return []
    forms = sorted({form for _, form in found} | {MSA_FORMS[form] for _, form in found})
    counts = lexicon.word_counts([normalize(form) for form in forms])
    findings: list[Finding] = []
    for number, form in found:
        colloquial = MSA_FORMS[form]
        evidence = (
            f"{form}: {counts.get(form, 0)} hits, {colloquial}: {counts.get(normalize(colloquial), 0)} hits"
        )
        findings.append(Finding(number, LintIssue.MSA_FORM, form, evidence, colloquial))
    return findings
