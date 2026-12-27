import json
import re
from dataclasses import dataclass, field
from enum import StrEnum

from kalam.domain.coverage import DIRECTION_MARKS

RLM, RLI, PDI = "\u200f", "\u2067", "\u2069"
PLACEHOLDER = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")
PARAGRAPH_BREAK = re.compile(r"\n\s*\n")
DEFAULT_TEMPERATURE = 0.3
DEFAULT_MAX_TOKENS = 4000
DEFAULT_FIND_LIMIT = 2


class StepKind(StrEnum):
    LLM = "llm"
    CORPUS_FIND = "corpus_find"
    CORPUS_COVER = "corpus_cover"
    DIRECTION = "direction"
    GLOSSARY = "glossary"
    NORMALIZE = "normalize"


class ParseMode(StrEnum):
    TEXT = "text"
    JSON_LIST = "json_list"


class ReasoningEffort(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Destination(StrEnum):
    DOC = "doc"
    TELEPROMPTER = "teleprompter"
    REPO = "repo"
    CHAT = "chat"


class InputType(StrEnum):
    TEXT = "text"
    CHOICE = "choice"


class InvalidWorkflowError(ValueError):
    pass


class MissingVariableError(KeyError):
    pass


@dataclass(frozen=True)
class InputSpec:
    name: str
    label: str
    type: InputType
    options: tuple[str, ...] = ()
    default: str = ""


@dataclass(frozen=True)
class Step:
    id: str
    kind: StepKind
    output: str


@dataclass(frozen=True)
class LlmStep(Step):
    prompt: str = ""
    system: str = ""
    model: str | None = None
    temperature: float = DEFAULT_TEMPERATURE
    max_tokens: int = DEFAULT_MAX_TOKENS
    reasoning_effort: ReasoningEffort | None = None
    parse: ParseMode = ParseMode.TEXT


@dataclass(frozen=True)
class FindStep(Step):
    phrases: str = ""
    limit: int = DEFAULT_FIND_LIMIT


@dataclass(frozen=True)
class CoverStep(Step):
    text: str = ""


@dataclass(frozen=True)
class DirectionStep(Step):
    text: str = ""
    destination: str = ""


@dataclass(frozen=True)
class GlossaryEntry:
    term: str
    say: str
    sense: str = ""
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class GlossaryStep(Step):
    text: str = ""
    entries: tuple[GlossaryEntry, ...] = ()


@dataclass(frozen=True)
class Replacement:
    old: str
    new: str


@dataclass(frozen=True)
class NormalizeStep(Step):
    text: str = ""
    rules: tuple[Replacement, ...] = ()


@dataclass(frozen=True)
class WorkflowDef:
    name: str
    title: str
    description: str
    inputs: tuple[InputSpec, ...]
    steps: tuple[Step, ...]
    result: str
    raw: dict = field(default_factory=dict, compare=False)


Context = dict[str, str | list[str]]


def render_template(template: str, context: Context) -> str:
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in context:
            raise MissingVariableError(name)
        value = context[name]
        return "\n".join(value) if isinstance(value, list) else value

    return PLACEHOLDER.sub(replace, template)


def parse_json_list(text: str) -> list[str]:
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        raise ValueError("expected a JSON list of strings")
    items = json.loads(text[start : end + 1])
    return [str(item).strip() for item in items if str(item).strip()]


def strip_marks(text: str) -> str:
    return DIRECTION_MARKS.sub("", text).strip()


def apply_direction(text: str, destination: Destination) -> str:
    blocks = [strip_marks(block) for block in PARAGRAPH_BREAK.split(text.strip()) if strip_marks(block)]
    if destination is Destination.TELEPROMPTER:
        return "\n\n".join(blocks)
    if destination is Destination.DOC:
        return "\n\n".join(f"{RLI}{block}{PDI}" for block in blocks)
    return "\n\n".join(f"{RLM}{block}" for block in blocks)


def used_variables(template: str) -> set[str]:
    return set(PLACEHOLDER.findall(template))


def step_reads(step: Step) -> set[str]:
    if isinstance(step, LlmStep):
        return used_variables(step.prompt) | used_variables(step.system)
    if isinstance(step, FindStep):
        return {step.phrases}
    if isinstance(step, CoverStep):
        return {step.text}
    if isinstance(step, DirectionStep):
        return {step.text, step.destination}
    if isinstance(step, (GlossaryStep, NormalizeStep)):
        return {step.text}
    return set()


def parse_step(raw: dict) -> Step:
    try:
        step_id = str(raw["id"])
        kind = StepKind(raw["kind"])
    except (KeyError, ValueError) as error:
        raise InvalidWorkflowError(f"step needs a valid id and kind: {raw!r}") from error
    output = str(raw.get("output", step_id))
    if kind is StepKind.LLM:
        effort = raw.get("reasoning_effort")
        return LlmStep(
            id=step_id,
            kind=kind,
            output=output,
            prompt=str(raw["prompt"]),
            system=str(raw.get("system", "")),
            model=raw.get("model"),
            temperature=float(raw.get("temperature", DEFAULT_TEMPERATURE)),
            max_tokens=int(raw.get("max_tokens", DEFAULT_MAX_TOKENS)),
            reasoning_effort=ReasoningEffort(effort) if effort else None,
            parse=ParseMode(raw.get("parse", ParseMode.TEXT.value)),
        )
    if kind is StepKind.CORPUS_FIND:
        return FindStep(
            id=step_id,
            kind=kind,
            output=output,
            phrases=str(raw["phrases"]),
            limit=int(raw.get("limit", DEFAULT_FIND_LIMIT)),
        )
    if kind is StepKind.CORPUS_COVER:
        return CoverStep(id=step_id, kind=kind, output=output, text=str(raw["text"]))
    if kind is StepKind.GLOSSARY:
        return GlossaryStep(
            id=step_id,
            kind=kind,
            output=output,
            text=str(raw["text"]),
            entries=tuple(parse_glossary_entry(entry) for entry in raw.get("entries", [])),
        )
    if kind is StepKind.NORMALIZE:
        return NormalizeStep(
            id=step_id,
            kind=kind,
            output=output,
            text=str(raw["text"]),
            rules=tuple(parse_replacement(rule) for rule in raw.get("rules", [])),
        )
    return DirectionStep(
        id=step_id, kind=kind, output=output, text=str(raw["text"]), destination=str(raw["destination"])
    )


def parse_glossary_entry(raw: dict) -> GlossaryEntry:
    try:
        return GlossaryEntry(
            term=str(raw["term"]),
            say=str(raw["say"]),
            sense=str(raw.get("sense", "")),
            aliases=tuple(str(alias) for alias in raw.get("aliases", [])),
        )
    except KeyError as error:
        raise InvalidWorkflowError(f"glossary entry needs term and say: {raw!r}") from error


def parse_replacement(raw: dict) -> Replacement:
    try:
        return Replacement(old=str(raw["from"]), new=str(raw["to"]))
    except KeyError as error:
        raise InvalidWorkflowError(f"rule needs from and to: {raw!r}") from error


def parse_input(raw: dict) -> InputSpec:
    try:
        return InputSpec(
            name=str(raw["name"]),
            label=str(raw.get("label", raw["name"])),
            type=InputType(raw.get("type", InputType.TEXT.value)),
            options=tuple(str(option) for option in raw.get("options", [])),
            default=str(raw.get("default", "")),
        )
    except (KeyError, ValueError) as error:
        raise InvalidWorkflowError(f"invalid input: {raw!r}") from error


def parse_workflow(raw: dict) -> WorkflowDef:
    try:
        steps = tuple(parse_step(step) for step in raw["steps"])
        workflow = WorkflowDef(
            name=str(raw["name"]),
            title=str(raw.get("title", raw["name"])),
            description=str(raw.get("description", "")),
            inputs=tuple(parse_input(spec) for spec in raw.get("inputs", [])),
            steps=steps,
            result=str(raw["result"]),
            raw=raw,
        )
    except KeyError as error:
        raise InvalidWorkflowError(f"missing field {error}") from error
    except InvalidWorkflowError:
        raise
    except (AttributeError, TypeError, ValueError) as error:
        raise InvalidWorkflowError(f"a field has the wrong type: {error}") from error
    validate_references(workflow)
    return workflow


def validate_references(workflow: WorkflowDef) -> None:
    if not workflow.steps:
        raise InvalidWorkflowError("a workflow needs at least one step")
    ids = [step.id for step in workflow.steps]
    if len(set(ids)) != len(ids):
        raise InvalidWorkflowError("step ids must be unique")
    known = {spec.name for spec in workflow.inputs}
    for step in workflow.steps:
        unknown = step_reads(step) - known
        if unknown:
            raise InvalidWorkflowError(f"step '{step.id}' reads {sorted(unknown)} before anything sets it")
        known.add(step.output)
    if workflow.result not in known:
        raise InvalidWorkflowError(f"result '{workflow.result}' is never produced")


class RunStatus(StrEnum):
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


@dataclass(frozen=True)
class RunRecord:
    id: str
    workflow: str
    inputs: dict
    status: RunStatus
    steps: list[dict]
    result: str | None
    created_at: str
