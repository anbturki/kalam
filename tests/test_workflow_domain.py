import json

import pytest
from workflow_fakes import SMALL_WORKFLOW

from kalam.domain.workflow import (
    Destination,
    InvalidWorkflowError,
    MissingVariableError,
    apply_direction,
    parse_json_list,
    parse_workflow,
    render_template,
)

RLM, RLI, PDI = "\u200f", "\u2067", "\u2069"


def test_template_fills_values_and_joins_lists():
    assert render_template("a {{x}} b {{ y }}", {"x": "1", "y": ["p", "q"]}) == "a 1 b p\nq"


def test_template_names_the_missing_variable():
    with pytest.raises(MissingVariableError, match="nope"):
        render_template("{{nope}}", {})


def test_json_list_is_found_inside_chatter():
    assert parse_json_list('Sure!\n["تيم", " سيرفر ", ""]\nDone') == ["تيم", "سيرفر"]
    with pytest.raises(ValueError):
        parse_json_list("no list here")


def test_direction_per_destination():
    text = f"{RLM}أول فقرة\n\n{RLI}تاني فقرة{PDI}"
    assert apply_direction(text, Destination.TELEPROMPTER) == "أول فقرة\n\nتاني فقرة"
    assert apply_direction(text, Destination.DOC) == f"{RLI}أول فقرة{PDI}\n\n{RLI}تاني فقرة{PDI}"
    assert apply_direction(text, Destination.CHAT) == f"{RLM}أول فقرة\n\n{RLM}تاني فقرة"


def test_small_workflow_parses():
    workflow = parse_workflow(SMALL_WORKFLOW)
    assert [s.id for s in workflow.steps] == ["terms", "evidence", "draft", "cover", "final"]


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda w: w["steps"].append(dict(w["steps"][0])), "unique"),
        (lambda w: w["steps"][1].update(phrases="ghost"), "before anything sets it"),
        (lambda w: w.update(result="ghost"), "never produced"),
        (lambda w: w["steps"][0].update(kind="teleport"), "valid id and kind"),
        (lambda w: w.update(steps=[]), "at least one step"),
    ],
)
def test_invalid_definitions_are_rejected(mutate, message):
    raw = json.loads(json.dumps(SMALL_WORKFLOW))
    mutate(raw)
    with pytest.raises(InvalidWorkflowError, match=message):
        parse_workflow(raw)
