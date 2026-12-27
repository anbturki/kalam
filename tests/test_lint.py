from workflow_fakes import FakeLexicon

from kalam.application.lint import lint_script
from kalam.domain.lint import LintIssue
from kalam.domain.terms import Term, TermStatus


class MemoryTermSheet:
    def __init__(self, terms: list[Term]) -> None:
        self.terms = terms

    def save(self, term: Term) -> None:
        self.terms.append(term)

    def all(self) -> list[Term]:
        return self.terms

    def delete(self, english: str) -> bool:
        return False


def issues(script: str, terms: list[Term] | None = None) -> list[tuple[int, str, str]]:
    found = lint_script(script, FakeLexicon(), MemoryTermSheet(terms or []))
    return [(f.line, f.issue.value, f.text) for f in found]


def test_msa_forms_are_flagged_with_the_colloquial_suggestion():
    found = lint_script("هذا هو السيرفر", FakeLexicon(), MemoryTermSheet([]))

    msa = [f for f in found if f.issue is LintIssue.MSA_FORM]
    assert [(f.line, f.text, f.suggestion) for f in msa] == [(1, "هذا", "ده")]
    assert "هذا: 3 hits" in msa[0].evidence


def test_connector_is_flagged_from_the_third_use():
    script = "طب ازاي\nطب ليه\nطب كده"

    assert [i for i in issues(script) if i[1] == "connector-repeated"] == [(3, "connector-repeated", "طب")]


def test_avoided_wording_is_flagged_with_the_stored_term():
    term = Term("request", "ريكويست", status=TermStatus.LOCKED, avoid=("طلب",))

    found = lint_script("بنبعت طلب للسيرفر", FakeLexicon(), MemoryTermSheet([term]))

    conflict = [f for f in found if f.issue is LintIssue.TERM_CONFLICT]
    assert [(f.line, f.text, f.suggestion) for f in conflict] == [(1, "طلب", "ريكويست")]
    assert "locked" in conflict[0].evidence


def test_word_with_no_hits_is_reported_on_its_line():
    found = issues("اول سطر\nبنشغل سيرفرات كتير")

    assert (2, "unknown-word", "سيرفرات") in found


def test_avoided_wording_is_found_behind_the_article_and_attached_particles():
    term = Term("request", "ريكويست", avoid=("طلب",))

    found = lint_script("بنبعت الطلب\nبالطلب كمان", FakeLexicon(), MemoryTermSheet([term]))

    conflicts = [(f.line, f.text) for f in found if f.issue is LintIssue.TERM_CONFLICT]
    assert conflicts == [(1, "طلب"), (2, "طلب")]


def test_back_to_back_connectors_are_all_counted():
    found = [i for i in issues("وبعدين وبعدين وبعدين وبعدين") if i[1] == "connector-repeated"]

    assert len(found) == 2
