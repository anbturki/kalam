def test_glossary_step_lists_only_terms_found_in_the_text():
    from kalam.application.workflow_engine import NO_GLOSSARY_TERMS, WorkflowEngine
    from kalam.domain.workflow import parse_workflow

    raw = {
        "name": "g",
        "inputs": [{"name": "english"}],
        "result": "terms",
        "steps": [
            {
                "id": "terms",
                "kind": "glossary",
                "text": "english",
                "entries": [
                    {
                        "term": "on-premises",
                        "say": "على سيرفرات الشركة",
                        "sense": "not a website",
                        "aliases": ["on-prem"],
                    },
                    {"term": "cloud", "say": "الكلاود"},
                ],
            }
        ],
    }
    engine = WorkflowEngine(None, None, "m")  # type: ignore[arg-type]
    workflow = parse_workflow(raw)

    hit = engine.run(workflow, {"english": "Run it On-Prem, not in a cloudy way"}, lambda *_: None)
    miss = engine.run(workflow, {"english": "nothing here"}, lambda *_: None)

    assert hit == "on-premises -> على سيرفرات الشركة (not a website)"
    assert miss == NO_GLOSSARY_TERMS


def test_normalize_step_unifies_spellings_on_whole_words_only():
    from kalam.application.workflow_engine import WorkflowEngine
    from kalam.domain.workflow import parse_workflow

    raw = {
        "name": "n",
        "inputs": [{"name": "text"}],
        "result": "out",
        "steps": [
            {
                "id": "out",
                "kind": "normalize",
                "text": "text",
                "rules": [{"from": "علشان", "to": "عشان"}, {"from": "‑", "to": "-"}],
            }
        ],
    }
    engine = WorkflowEngine(None, None, "m")  # type: ignore[arg-type]

    result = engine.run(parse_workflow(raw), {"text": "علشان كده on‑premises وعلشانك"}, lambda *_: None)

    assert result == "عشان كده on-premises وعلشانك"


def test_a_run_whose_job_is_gone_or_finished_is_closed_as_failed():
    from job_fakes import MemoryJobStore
    from workflow_fakes import MemoryWorkflowStore

    from kalam.application.workflow_runs import close_orphan_runs
    from kalam.domain.jobs import Job, JobKind, JobStatus
    from kalam.domain.workflow import RunStatus

    workflows, jobs = MemoryWorkflowStore(), MemoryJobStore()
    workflows.create_run("w", {}, "gone")
    workflows.create_run("w", {}, "live")
    jobs.create(Job("live", JobKind.WORKFLOW, JobStatus.RUNNING, "t", {}, {}))

    closed = close_orphan_runs(workflows, jobs)

    assert closed == 1
    assert workflows.run("gone").status is RunStatus.FAILED
    assert workflows.run("live").status is RunStatus.RUNNING
