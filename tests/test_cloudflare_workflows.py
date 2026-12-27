import json

import pytest
from job_fakes import MemoryJobStore

from kalam.adapters.cloudflare_workflows import (
    CloudflareWorkflowExecutor,
    WorkflowStartError,
    transcribe_params,
)
from kalam.domain.jobs import Job, JobKind, JobStatus


class Recorder:
    def __init__(self, result: dict | None = None, error: Exception | None = None) -> None:
        self.calls: list[tuple[str, str, dict]] = []
        self.result = result if result is not None else {"success": True}
        self.error = error

    def __call__(self, method: str, url: str, body: dict) -> dict:
        self.calls.append((method, url, body))
        if self.error:
            raise self.error
        return self.result


def make(call: Recorder) -> tuple[CloudflareWorkflowExecutor, MemoryJobStore, Job]:
    store = MemoryJobStore()
    job = Job("j1", JobKind.EMBED, "embed", {"model": "bge-m3"})
    store.create(job)
    executor = CloudflareWorkflowExecutor(store, {JobKind.EMBED: "kalam-embed"}, call, "acct")
    return executor, store, job


def test_start_creates_an_instance_with_the_job_id_and_json_params():
    call = Recorder()
    executor, _, job = make(call)

    executor.start(job)

    method, url, body = call.calls[0]
    assert method == "POST"
    assert url.endswith("/accounts/acct/workflows/kalam-embed/instances")
    assert body["instance_id"] == "j1"
    assert json.loads(body["params"]) == {"jobId": "j1", "model": "bge-m3"}


def test_a_failed_start_marks_the_job_failed():
    executor, store, job = make(Recorder(error=OSError("503")))

    with pytest.raises(WorkflowStartError):
        executor.start(job)

    assert store.get("j1").status is JobStatus.FAILED
    assert "503" in store.get("j1").error


def test_cancel_terminates_the_instance_and_marks_the_job_cancelled():
    call = Recorder()
    executor, store, _ = make(call)

    executor.cancel("j1")

    method, url, body = call.calls[0]
    assert (method, body) == ("PATCH", {"status": "terminate"})
    assert url.endswith("/workflows/kalam-embed/instances/j1/status")
    assert store.get("j1").status is JobStatus.CANCELLED


def test_cancel_still_marks_the_job_when_the_instance_already_ended():
    executor, store, _ = make(Recorder(error=OSError("400")))

    executor.cancel("j1")

    assert store.get("j1").status is JobStatus.CANCELLED


def test_a_workflow_run_sends_its_name_and_inputs():
    call = Recorder()
    store = MemoryJobStore()
    job = Job("w1", JobKind.WORKFLOW, "t", {"workflow": "translate-egyptian", "inputs": {"english": "hi"}})
    store.create(job)

    CloudflareWorkflowExecutor(store, {JobKind.WORKFLOW: "kalam-run"}, call, "acct").start(job)

    assert json.loads(call.calls[0][2]["params"]) == {
        "jobId": "w1",
        "workflow": "translate-egyptian",
        "inputs": {"english": "hi"},
    }
    assert call.calls[0][1].endswith("/workflows/kalam-run/instances")


def test_transcribe_params_carry_the_video_and_its_audio_windows():
    request = {
        "video_id": "own-1",
        "title": "Take",
        "url": "",
        "channel": "",
        "upload_date": "",
        "language": "ar",
        "collection": "own",
        "keys": ["kalam/audio/run/part-0000.mp3"],
    }
    job = Job("j1", JobKind.TRANSCRIBE, "Take", request)

    params = transcribe_params(job)

    assert params["jobId"] == "j1"
    assert params["videoId"] == "own-1"
    assert params["keys"] == ["kalam/audio/run/part-0000.mp3"]
