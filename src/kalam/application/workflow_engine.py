import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from kalam.application.events import Emit, EventKind
from kalam.domain.coverage import Coverage, WordStatus, classify, distinct_forms, tokens
from kalam.domain.models import CorpusScope, Sense
from kalam.domain.workflow import (
    Context,
    CoverStep,
    Destination,
    DirectionStep,
    FindStep,
    GlossaryEntry,
    GlossaryStep,
    LlmStep,
    NormalizeStep,
    ParseMode,
    Step,
    StepKind,
    WorkflowDef,
    apply_direction,
    parse_json_list,
    render_template,
)
from kalam.ports.lexicon import Lexicon
from kalam.ports.llm import LlmClient, LlmRequest

NO_GLOSSARY_TERMS = "(no glossary terms in this text)"


def matching_entries(text: str, entries: tuple[GlossaryEntry, ...]) -> list[GlossaryEntry]:
    lowered = text.lower()
    return [
        entry
        for entry in entries
        if any(whole_word(lowered, name.lower()) for name in (entry.term, *entry.aliases))
    ]


def glossary_lines(found: list[GlossaryEntry]) -> str:
    if not found:
        return NO_GLOSSARY_TERMS
    return "\n".join(
        f"{entry.term} -> {entry.say}" + (f" ({entry.sense})" if entry.sense else "") for entry in found
    )


def whole_word(text: str, word: str) -> bool:
    return re.search(boundary_pattern(word), text) is not None


def boundary_pattern(word: str) -> str:
    start = r"(?<!\w)" if re.match(r"\w", word[0]) else ""
    end = r"(?!\w)" if re.match(r"\w", word[-1]) else ""
    return f"{start}{re.escape(word)}{end}"


def replace_whole(text: str, old: str, new: str) -> tuple[str, int]:
    return re.subn(boundary_pattern(old), lambda _: new, text)


class StepFailedError(RuntimeError):
    pass


class MissingInputError(ValueError):
    pass


class StepStatus(StrEnum):
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True)
class StepOutput:
    value: str | list[str]
    data: dict | list | None = None


Handler = Callable[[Step, Context], StepOutput]


def as_text(value: str | list[str]) -> str:
    return "\n".join(value) if isinstance(value, list) else value


def coverage_data(coverage: Coverage) -> dict:
    return {
        "total": coverage.total,
        "ok": coverage.count(WordStatus.OK),
        "near": coverage.count(WordStatus.NEAR),
        "missing": coverage.count(WordStatus.MISSING),
        "near_words": sorted({w.word for w in coverage.words if w.status is WordStatus.NEAR}),
        "missing_words": sorted({w.word for w in coverage.words if w.status is WordStatus.MISSING}),
    }


def coverage_summary(data: dict) -> str:
    share = round(100 * data["ok"] / data["total"]) if data["total"] else 0
    lines = [f"ok {data['ok']}/{data['total']} ({share}%), near {data['near']}, missing {data['missing']}"]
    if data["missing_words"]:
        lines.append("missing: " + " ".join(data["missing_words"]))
    if data["near_words"]:
        lines.append("near: " + " ".join(data["near_words"]))
    return "\n".join(lines)


class WorkflowEngine:
    def __init__(self, llm: LlmClient, lexicon: Lexicon, default_model: str) -> None:
        self.llm = llm
        self.lexicon = lexicon
        self.default_model = default_model
        self.handlers: dict[StepKind, Handler] = {
            StepKind.LLM: self._llm,
            StepKind.CORPUS_FIND: self._find,
            StepKind.CORPUS_COVER: self._cover,
            StepKind.DIRECTION: self._direction,
            StepKind.GLOSSARY: self._glossary,
            StepKind.NORMALIZE: self._normalize,
        }

    def run(self, workflow: WorkflowDef, inputs: dict[str, str], emit: Emit) -> str:
        context = self._start_context(workflow, inputs)
        total = len(workflow.steps)
        for index, step in enumerate(workflow.steps, start=1):
            self._emit_step(emit, step, index, total, StepStatus.RUNNING)
            started = time.monotonic()
            try:
                result = self.handlers[step.kind](step, context)
            except Exception as error:
                self._emit_step(emit, step, index, total, StepStatus.FAILED, error=str(error))
                raise StepFailedError(f"step '{step.id}' failed: {error}") from error
            context[step.output] = result.value
            seconds = round(time.monotonic() - started, 1)
            self._emit_step(
                emit,
                step,
                index,
                total,
                StepStatus.DONE,
                output=as_text(result.value),
                data=result.data,
                seconds=seconds,
            )
        final = as_text(context[workflow.result])
        emit(EventKind.RESULT, {"workflow": workflow.name, "result": final})
        return final

    @staticmethod
    def _start_context(workflow: WorkflowDef, inputs: dict[str, str]) -> Context:
        context: Context = {}
        for spec in workflow.inputs:
            value = inputs.get(spec.name, spec.default)
            if value == "":
                raise MissingInputError(f"input '{spec.name}' is required")
            context[spec.name] = value
        return context

    @staticmethod
    def _emit_step(
        emit: Emit, step: Step, index: int, total: int, status: StepStatus, **fields: object
    ) -> None:
        emit(
            EventKind.STEP,
            {
                "step_id": step.id,
                "kind": step.kind.value,
                "index": index,
                "total": total,
                "status": status.value,
            }
            | fields,
        )

    def _llm(self, step: Step, context: Context) -> StepOutput:
        assert isinstance(step, LlmStep)
        request = LlmRequest(
            system=render_template(step.system, context),
            prompt=render_template(step.prompt, context),
            model=step.model or self.default_model,
            temperature=step.temperature,
            max_tokens=step.max_tokens,
            reasoning_effort=step.reasoning_effort.value if step.reasoning_effort else None,
        )
        text = self.llm.complete(request)
        if step.parse is ParseMode.JSON_LIST:
            return StepOutput(parse_json_list(text))
        return StepOutput(text)

    def _find(self, step: Step, context: Context) -> StepOutput:
        assert isinstance(step, FindStep)
        phrases = context[step.phrases]
        found = [
            self.lexicon.phrase_hits(phrase, step.limit, CorpusScope(), Sense())
            for phrase in (phrases if isinstance(phrases, list) else [phrases])
        ]
        lines: list[str] = []
        data: list[dict] = []
        for hits in found:
            lines.append(f"{hits.phrase}: {hits.total} (own {hits.own}, reference {hits.reference})")
            lines += [f"  [{sample.collection.value}] {sample.text[:140]}" for sample in hits.samples]
            data.append(
                {"phrase": hits.phrase, "total": hits.total, "own": hits.own, "reference": hits.reference}
            )
        return StepOutput("\n".join(lines), data)

    def _cover(self, step: Step, context: Context) -> StepOutput:
        assert isinstance(step, CoverStep)
        words = tokens(as_text(context[step.text]))
        forms = distinct_forms(words)
        counts = self.lexicon.word_counts(forms)
        stems = self.lexicon.stem_known(forms)
        data = coverage_data(Coverage(tuple(classify(word, counts, stems) for word in words)))
        return StepOutput(coverage_summary(data), data)

    @staticmethod
    def _glossary(step: Step, context: Context) -> StepOutput:
        assert isinstance(step, GlossaryStep)
        found = matching_entries(as_text(context[step.text]), step.entries)
        data = [{"term": entry.term, "say": entry.say, "sense": entry.sense} for entry in found]
        return StepOutput(glossary_lines(found), data)

    @staticmethod
    def _normalize(step: Step, context: Context) -> StepOutput:
        assert isinstance(step, NormalizeStep)
        text = as_text(context[step.text])
        changes: list[dict] = []
        for rule in step.rules:
            text, count = replace_whole(text, rule.old, rule.new)
            if count:
                changes.append({"from": rule.old, "to": rule.new, "count": count})
        return StepOutput(text, changes)

    @staticmethod
    def _direction(step: Step, context: Context) -> StepOutput:
        assert isinstance(step, DirectionStep)
        destination = Destination(as_text(context[step.destination]))
        return StepOutput(apply_direction(as_text(context[step.text]), destination))
