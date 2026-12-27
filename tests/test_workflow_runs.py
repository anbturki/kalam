import json

import pytest
from workflow_fakes import SMALL_WORKFLOW, FakeLexicon, FakeLlm, MemoryWorkflowStore

from kalam.application.workflow_engine import WorkflowEngine
from kalam.application.workflow_runs import (
    UnknownWorkflowError,
    load_workflow,
    run_workflow,
    save_workflow,
    seed_defaults,
)
from kalam.domain.workflow import InvalidWorkflowError, RunStatus, parse_workflow


def engine(replies):
    return WorkflowEngine(FakeLlm(replies), FakeLexicon(), "m")


def test_seed_inlines_prompt_files_and_never_overwrites_edits(tmp_path):
    (tmp_path / "prompts").mkdir()
    (tmp_path / "prompts" / "rules.md").write_text("RULES\n")
    raw = json.loads(json.dumps(SMALL_WORKFLOW))
    raw["steps"][2]["system_file"] = "prompts/rules.md"
    raw["steps"][2]["system"] = "extra"
    (tmp_path / "small.json").write_text(json.dumps(raw))
    store = MemoryWorkflowStore()

    assert seed_defaults(store, tmp_path) == ["small"]
    assert store.defs["small"]["steps"][2]["system"] == "RULES\n\nextra"
    assert "system_file" not in store.defs["small"]["steps"][2]

    store.defs["small"]["title"] = "edited"
    assert seed_defaults(store, tmp_path) == []
    assert store.defs["small"]["title"] == "edited"


def test_save_rejects_invalid_definitions_without_storing():
    store = MemoryWorkflowStore()
    with pytest.raises(InvalidWorkflowError):
        save_workflow(store, {"name": "bad", "steps": [], "result": "x"})
    assert store.defs == {}


def test_unknown_workflow_is_named():
    with pytest.raises(UnknownWorkflowError):
        load_workflow(MemoryWorkflowStore(), "ghost")


def test_run_persists_steps_and_result():
    store = MemoryWorkflowStore()
    save_workflow(store, SMALL_WORKFLOW)
    events = []
    result = run_workflow(
        engine(['["تيم"]', "نص"]),
        store,
        load_workflow(store, "small"),
        {"english": "x", "destination": "teleprompter"},
        lambda kind, fields: events.append(kind.value),
    )

    record = next(iter(store.records.values()))
    assert result == "نص" and record.result == "نص" and record.status is RunStatus.DONE
    assert [s["step_id"] for s in record.steps] == ["terms", "evidence", "draft", "cover", "final"]
    assert events[0] == "run" and events[-1] == "result"


def test_failed_run_is_recorded_with_the_steps_that_finished():
    store = MemoryWorkflowStore()
    workflow = parse_workflow(SMALL_WORKFLOW)
    with pytest.raises(Exception, match="terms"):
        run_workflow(engine(["not json"]), store, workflow, {"english": "x"}, lambda kind, fields: None)

    record = next(iter(store.records.values()))
    assert record.status is RunStatus.FAILED and record.result is None
    assert record.steps[0]["status"] == "failed"


def test_a_run_can_take_the_id_of_its_job():
    store = MemoryWorkflowStore()
    run_workflow(
        engine(['["تيم"]', "نص"]),
        store,
        parse_workflow(SMALL_WORKFLOW),
        {"english": "x", "destination": "teleprompter"},
        lambda kind, fields: None,
        "job-1",
    )
    assert "job-1" in store.records
