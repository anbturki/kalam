import json
from pathlib import Path

from kalam.application.events import Emit, EventKind
from kalam.application.workflow_engine import StepStatus, WorkflowEngine
from kalam.domain.jobs import FINISHED
from kalam.domain.workflow import RunStatus, WorkflowDef, parse_workflow
from kalam.ports.jobs import JobStore
from kalam.ports.workflows import WorkflowStore

FILE_KEYS = ("system", "prompt")
ORPHAN_SCAN_LIMIT = 1000
STEP_RECORD_FIELDS = ("step_id", "kind", "status", "output", "data", "seconds", "error")


class UnknownWorkflowError(KeyError):
    pass


def read_texts(directory: Path, names: str | list[str]) -> str:
    files = [names] if isinstance(names, str) else names
    return "\n\n".join((directory / name).read_text(encoding="utf-8").strip() for name in files)


def inline_files(raw: dict, directory: Path) -> dict:
    steps = []
    for step in raw["steps"]:
        merged = dict(step)
        for key in FILE_KEYS:
            file_key = f"{key}_file"
            if file_key in merged:
                text = read_texts(directory, merged.pop(file_key))
                inline = merged.get(key, "")
                merged[key] = f"{text}\n\n{inline}" if inline else text
        if "entries_file" in merged:
            merged["entries"] = json.loads(
                (directory / merged.pop("entries_file")).read_text(encoding="utf-8")
            )
        steps.append(merged)
    return {**raw, "steps": steps}


def read_seed(path: Path) -> dict:
    return inline_files(json.loads(path.read_text(encoding="utf-8")), path.parent)


def seed_defaults(store: WorkflowStore, directory: Path) -> list[str]:
    existing = {definition["name"] for definition in store.definitions()}
    added = []
    for path in sorted(directory.glob("*.json")):
        raw = read_seed(path)
        parse_workflow(raw)
        if raw["name"] not in existing:
            store.save_definition(raw)
            added.append(raw["name"])
    return added


def close_orphan_runs(workflows: WorkflowStore, jobs: JobStore) -> int:
    closed = 0
    for run in workflows.runs(None, ORPHAN_SCAN_LIMIT):
        if run.status is not RunStatus.RUNNING:
            continue
        job = jobs.get(run.id)
        if job is None or job.status in FINISHED:
            workflows.update_run(run.id, RunStatus.FAILED, run.steps, None)
            closed += 1
    return closed


def save_workflow(store: WorkflowStore, raw: dict) -> WorkflowDef:
    workflow = parse_workflow(raw)
    store.save_definition(raw)
    return workflow


def load_workflow(store: WorkflowStore, name: str) -> WorkflowDef:
    raw = store.definition(name)
    if raw is None:
        raise UnknownWorkflowError(name)
    return parse_workflow(raw)


def step_record(fields: dict) -> dict:
    return {key: fields[key] for key in STEP_RECORD_FIELDS if key in fields}


def run_workflow(
    engine: WorkflowEngine,
    store: WorkflowStore,
    workflow: WorkflowDef,
    inputs: dict[str, str],
    emit: Emit,
    run_id: str | None = None,
) -> str:
    run_id = store.create_run(workflow.name, inputs, run_id)
    steps: list[dict] = []
    emit(EventKind.RUN, {"run_id": run_id, "workflow": workflow.name})

    def record(kind: EventKind, fields: dict[str, object]) -> None:
        if kind is EventKind.STEP and fields["status"] != StepStatus.RUNNING.value:
            steps.append(step_record(fields))
            store.update_run(run_id, RunStatus.RUNNING, steps, None)
        emit(kind, fields)

    try:
        result = engine.run(workflow, inputs, record)
    except Exception:
        store.update_run(run_id, RunStatus.FAILED, steps, None)
        raise
    store.update_run(run_id, RunStatus.DONE, steps, result)
    return result
