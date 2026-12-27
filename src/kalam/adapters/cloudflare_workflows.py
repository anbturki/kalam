import json
import urllib.request
from collections.abc import Callable, Mapping

from kalam.adapters.workers_ai import API_BASE
from kalam.config import ACCOUNT_ID_VAR, WORKFLOWS_TOKEN_VAR, required_env
from kalam.domain.jobs import Job, JobKind, JobStatus
from kalam.ports.jobs import JobStore

TIMEOUT_SECONDS = 60

Call = Callable[[str, str, dict], dict]
ParamsFor = Callable[[Job], dict[str, object]]


class WorkflowStartError(RuntimeError):
    pass


def cloudflare_call(method: str, url: str, body: dict) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        method=method,
        headers={
            "Authorization": f"Bearer {required_env(WORKFLOWS_TOKEN_VAR)}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.load(response)


def embed_params(job: Job) -> dict[str, object]:
    return {"jobId": job.id, "model": job.request["model"]}


def workflow_params(job: Job) -> dict[str, object]:
    return {"jobId": job.id, "workflow": job.request["workflow"], "inputs": job.request["inputs"]}


def transcribe_params(job: Job) -> dict[str, object]:
    request = job.request
    return {
        "jobId": job.id,
        "videoId": request["video_id"],
        "title": request["title"],
        "url": request["url"],
        "channel": request["channel"],
        "uploadDate": request["upload_date"],
        "language": request["language"],
        "collection": request["collection"],
        "keys": request["keys"],
    }


PARAMS_FOR: Mapping[JobKind, ParamsFor] = {
    JobKind.EMBED: embed_params,
    JobKind.WORKFLOW: workflow_params,
    JobKind.TRANSCRIBE: transcribe_params,
}


class CloudflareWorkflowExecutor:
    def __init__(
        self,
        store: JobStore,
        workflows: Mapping[JobKind, str],
        call: Call = cloudflare_call,
        account_id: str | None = None,
    ) -> None:
        self.store = store
        self.workflows = dict(workflows)
        self.call = call
        self.account_id = account_id or required_env(ACCOUNT_ID_VAR)

    def start(self, job: Job) -> None:
        url = self._instances(job.kind)
        body = {"instance_id": job.id, "params": json.dumps(PARAMS_FOR[job.kind](job))}
        try:
            result = self.call("POST", url, body)
        except Exception as error:
            self.store.set_status(job.id, JobStatus.FAILED, f"could not start the workflow: {error}")
            raise WorkflowStartError(str(error)) from error
        if not result.get("success", False):
            self.store.set_status(
                job.id, JobStatus.FAILED, f"could not start the workflow: {result.get('errors')}"
            )

    def cancel(self, job_id: str) -> None:
        job = self.store.get(job_id)
        if job is None:
            return
        try:
            self.call("PATCH", f"{self._instances(job.kind)}/{job_id}/status", {"status": "terminate"})
        except OSError:
            pass
        self.store.set_status(job_id, JobStatus.CANCELLED)

    def _instances(self, kind: JobKind) -> str:
        return f"{API_BASE}/{self.account_id}/workflows/{self.workflows[kind]}/instances"
