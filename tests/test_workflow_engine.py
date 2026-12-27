import pytest
from workflow_fakes import SMALL_WORKFLOW, FakeLexicon, FakeLlm

from kalam.application.events import EventKind
from kalam.application.workflow_engine import MissingInputError, StepFailedError, WorkflowEngine
from kalam.domain.workflow import parse_workflow

RLI, PDI = "\u2067", "\u2069"


def run(replies, inputs):
    llm = FakeLlm(replies)
    events: list[tuple[EventKind, dict]] = []
    engine = WorkflowEngine(llm, FakeLexicon(), "model-x")
    result = engine.run(
        parse_workflow(SMALL_WORKFLOW), inputs, lambda kind, fields: events.append((kind, fields))
    )
    return result, llm, events


def test_context_flows_between_steps_and_result_is_returned():
    result, llm, _events = run(
        ['["تيم","سيرفر"]', "بيجيبوا سيرفرات"], {"english": "servers", "destination": "teleprompter"}
    )

    assert result == "بيجيبوا سيرفرات"
    assert llm.requests[0].prompt == "terms for servers"
    assert "تيم: 3 (own 2, reference 1)" in llm.requests[1].prompt
    assert llm.requests[1].system == "rules"
    assert llm.requests[1].model == "model-x"


def test_every_step_streams_running_then_done_and_ends_with_result():
    _, _, events = run(['["تيم"]', "نص"], {"english": "x", "destination": "teleprompter"})

    steps = [(f["step_id"], f["status"]) for kind, f in events if kind is EventKind.STEP]
    assert steps[:2] == [("terms", "running"), ("terms", "done")]
    assert steps[-1] == ("final", "done")
    assert events[-1][0] is EventKind.RESULT
    cover = next(
        f
        for kind, f in events
        if kind is EventKind.STEP and f["step_id"] == "cover" and f["status"] == "done"
    )
    assert cover["data"]["missing"] == 0 or cover["data"]["total"] >= 1


def test_direction_step_applies_the_chosen_destination():
    result, _, _ = run(['["تيم"]', "نص"], {"english": "x", "destination": "doc"})
    assert result == f"{RLI}نص{PDI}"


def test_missing_input_is_named():
    with pytest.raises(MissingInputError, match="english"):
        run([], {"destination": "doc"})


def test_failing_step_is_reported_and_stops_the_run():
    llm = FakeLlm(["not json"])
    events: list[tuple[EventKind, dict]] = []
    engine = WorkflowEngine(llm, FakeLexicon(), "m")
    with pytest.raises(StepFailedError, match="terms"):
        engine.run(
            parse_workflow(SMALL_WORKFLOW),
            {"english": "x"},
            lambda kind, fields: events.append((kind, fields)),
        )

    failed = [f for kind, f in events if kind is EventKind.STEP and f["status"] == "failed"]
    assert failed and failed[0]["step_id"] == "terms"
    assert all(kind is not EventKind.RESULT for kind, _ in events)
