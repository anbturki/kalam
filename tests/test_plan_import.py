import itertools

import pytest
from plan_fakes import MemoryPlanStore

from kalam.application.plan import PlanService
from kalam.application.plan_import import import_plan
from kalam.domain.plan import Level, PlanError, PlaylistKind, SourceStatus
from kalam.domain.plan_import import PlanDocumentError, parse_plan

DOC = """# AWS series: playlists and episodes

## Recommendation

Make 2 topic playlists.

| # | Playlist | Videos | Basics | Architect level | Biggest sources |
| --- | --- | --- | --- | --- | --- |
| 1 | <RLI>أساسيات AWS<PDI> | 2 | 1 | 1 | Technical Essentials M1 |
| 2 | Security | 1 | 1 | 0 | IAM Deep Dive (8h) |
|  | **Total** | **3** | **2** | **1** |  |

Also keep one umbrella playlist, «<RLI>AWS ببساطة<PDI>», and one Shorts playlist, «AWS in a minute».

## Release order

Each playlist builds on the ones to its left.

## How the repeated courses merge

| Course | Length | Lessons used |
| --- | --- | --- |
| **1. Foundations** | **\\~40m** |  |
| Technical Essentials, Module 1 | \\~40m | What is AWS, Regions |
| **2. Security** | **\\~8h** |  |
| Introduction to IAM | 10m | Repeats the above |
| Deep Dive: IAM | 8h | Policy evaluation |

Dropped: Well-Architected for Finance, which is retired and covers one industry only.

## Episodes

### 1. <RLI>أساسيات AWS<PDI>

| # | Title | Level | The problem on the board | Short |
| --- | --- | --- | --- | --- |
| 1 | What is cloud? | B | A shop's server can't handle a sale | Cloud is someone else's computer |
| 2 | Regions | A | One data center goes dark | Region vs AZ |

### 2. Security

| # | Title | Level | The problem on the board | Short |
| --- | --- | --- | --- | --- |
| 3 | Root user | B | One stolen password | Skip the root |

## Video format

Six to eight minutes.

## Rules and next steps

| Rule | Why |
| --- | --- |
| Explain in our own words | AWS owns the content |
"""
DOC = DOC.replace("<RLI>", chr(0x2067)).replace("<PDI>", chr(0x2069))


def test_the_document_becomes_playlists_episodes_sources_and_rules():
    parsed = parse_plan(DOC)

    assert parsed.title == "AWS series: playlists and episodes"
    names = [(p.name, p.kind) for p in parsed.playlists]
    assert names == [
        ("أساسيات AWS", PlaylistKind.TOPIC),
        ("Security", PlaylistKind.TOPIC),
        ("AWS ببساطة", PlaylistKind.UMBRELLA),
        ("AWS in a minute", PlaylistKind.SHORTS),
    ]
    foundations, security = parsed.playlists[0], parsed.playlists[1]
    assert [e.title for e in foundations.episodes] == ["What is cloud?", "Regions"]
    assert foundations.episodes[1].level is Level.ARCHITECT
    assert foundations.summary == "Biggest sources: Technical Essentials M1"
    assert foundations.sources[0].length == "~40m"
    assert security.sources[0].status is SourceStatus.REPEAT
    assert security.sources[1].status is SourceStatus.USED
    assert parsed.loose_sources[0].status is SourceStatus.DROPPED
    assert parsed.loose_sources[0].course == "Well-Architected for Finance"
    assert parsed.rules == [("Explain in our own words", "AWS owns the content")]
    assert parsed.ignored == ["Release order", "Video format"]


def test_a_document_without_playlists_is_rejected():
    with pytest.raises(PlanDocumentError):
        parse_plan("# Title\n\n## Recommendation\n\nNothing here.\n")
    with pytest.raises(PlanDocumentError):
        parse_plan("no heading at all")


def test_import_creates_records_and_refuses_a_duplicate_unless_replacing():
    counter = itertools.count(1)
    plan = PlanService(MemoryPlanStore(), lambda: f"id{next(counter)}")

    result = import_plan(plan, DOC)

    assert (result.playlists, result.episodes, result.sources, result.rules) == (4, 3, 4, 1)
    tree = plan.tree(result.series_id)
    assert tree.progress()["idea"] == 3
    with pytest.raises(PlanError):
        import_plan(plan, DOC)
    again = import_plan(plan, DOC, replace=True)
    assert len(plan.all_series()) == 1 and again.series_id != result.series_id
