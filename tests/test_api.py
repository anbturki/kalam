import time
from pathlib import Path

from edit_fakes import FakeChat, MemoryEditLog, MemoryTranslationHistory
from fastapi.testclient import TestClient
from job_fakes import MemoryJobStore
from plan_fakes import MemoryPlanStore
from teleprompter_fakes import MemoryScriptStore
from workflow_fakes import SMALL_WORKFLOW, FakeLexicon, FakeLlm, MemoryWorkflowStore

from kalam.adapters.embedders import EmbedModel
from kalam.adapters.http.app import create_app
from kalam.adapters.http.services import Services
from kalam.adapters.http.uploads import MEGABYTE, delete_job_uploads
from kalam.adapters.http.works import build_work
from kalam.application.jobs import JobRunner, JobStatus, ThreadExecutor
from kalam.application.plan import PlanService
from kalam.application.teleprompter import TeleprompterService
from kalam.application.translate import TranslateConfig
from kalam.application.translate_edits import TranslationEdits
from kalam.application.workflow_engine import WorkflowEngine
from kalam.domain.models import Cue, Transcript, TranscriptSource
from kalam.ports.index import IndexStats, VideoSummary

SRT = "1\n00:00:01,000 --> 00:00:03,000\nمرحبا بكم\n"


class MemoryStore:
    def __init__(self) -> None:
        self.saved: dict[str, Transcript] = {}

    def has(self, video_id: str) -> bool:
        return video_id in self.saved

    def save(self, transcript: Transcript) -> None:
        self.saved[transcript.video_id] = transcript

    def load(self, video_id: str) -> Transcript:
        return self.saved[video_id]

    def ids(self) -> list[str]:
        return sorted(self.saved)

    def stored_among(self, video_ids: list[str]) -> set[str]:
        return set(video_ids) & set(self.saved)

    def summaries(self) -> list[VideoSummary]:
        return [
            VideoSummary(t.video_id, t.title, t.channel, t.upload_date, t.source.value, t.language, 0, 0)
            for t in self.saved.values()
        ]

    def delete(self, video_id: str) -> None:
        self.saved.pop(video_id, None)


class FakeIndex:
    def __init__(self) -> None:
        self.deleted: list[str] = []
        self.replaced: list[str] = []

    def stats(self) -> IndexStats:
        return IndexStats(0, 0, 0)

    def videos(self) -> list:
        return []

    def delete(self, video_id: str) -> None:
        self.deleted.append(video_id)

    def replace(self, transcript, chunks) -> None:
        self.replaced.append(transcript.video_id)

    def video_ids(self) -> set[str]:
        return set(self.replaced)


class FakeVectors:
    def pending(self, model: str) -> list:
        return []

    def embedded_count(self, model: str) -> int:
        return 0


class FakeEmbedder:
    tag = "fake"


class FakeWhisper:
    def transcribe(self, audio: Path, language: str) -> list[Cue]:
        return [Cue(0.0, 1.0, "hello")]


def make_client(
    tmp_path: Path, llm_replies: list[str] | None = None
) -> tuple[TestClient, MemoryStore, FakeIndex]:
    workflow_store = MemoryWorkflowStore()
    jobs = MemoryJobStore()
    store = MemoryStore()
    index = FakeIndex()
    plan_store = MemoryPlanStore()
    services = Services(
        index=index,
        vectors=FakeVectors(),
        store=store,
        embedder_for=lambda model: FakeEmbedder(),
        ingest_for=lambda whisper, own: None,
        queries=list,
        models=(EmbedModel.BGE_M3,),
        imports_dir=tmp_path / "imports",
        transcriber=FakeWhisper,
        workflows=workflow_store,
        engine=WorkflowEngine(FakeLlm(llm_replies or []), FakeLexicon(), "m"),
        workflows_dir=tmp_path / "workflows",
        jobs=jobs,
        plan=PlanService(plan_store),
        teleprompter=TeleprompterService(MemoryScriptStore(), plan_store),
        lexicon=FakeLexicon(),
        chat=FakeChat(),
        llm_model="m",
        edits=TranslationEdits(MemoryEditLog()),
        history=MemoryTranslationHistory(),
        translate_config=TranslateConfig(system="s", glossary=(), spelling=()),
    )
    executor = ThreadExecutor(
        jobs,
        lambda job: build_work(job, services),
        clean_up=lambda job: delete_job_uploads(job, services.imports_dir),
    )
    app = create_app(services, JobRunner(jobs, executor), max_upload_mb=1)
    client = TestClient(app, base_url="http://localhost")
    return client, store, index


def wait_for_job(client: TestClient, job_id: str) -> dict:
    for _ in range(50):
        job = client.get(f"/jobs/{job_id}").json()
        if job["status"] in (JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED):
            return job
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def test_options_and_missing_video(tmp_path):
    client, _, _ = make_client(tmp_path)
    assert client.get("/options").json()["models"] == ["bge-m3"]
    assert client.get("/videos/nope").status_code == 404


def test_upload_import_stores_a_transcript_and_streams_the_event(tmp_path):
    client, store, index = make_client(tmp_path)

    response = client.post(
        "/imports",
        files={"files": ("episode.srt", SRT.encode(), "application/x-subrip")},
        data={"language": "ar", "title": "Episode"},
    )
    job = wait_for_job(client, response.json()[0]["id"])

    assert response.status_code == 202
    assert job["status"] == "done"
    saved = next(iter(store.saved.values()))
    assert saved.title == "Episode"
    assert index.replaced == [saved.video_id]
    assert [cue.text for cue in saved.cues] == ["مرحبا بكم"]
    assert client.get(f"/videos/{saved.video_id}").json()["cues"][0]["text"] == "مرحبا بكم"
    stream = client.get(f"/jobs/{job['id']}/events").text
    assert "event: backlog" in stream and '"event": "video"' in stream
    assert "event: end" in stream


def test_uploads_are_checked_limited_and_never_kept(tmp_path):
    client, _, index = make_client(tmp_path)
    imports = tmp_path / "imports"

    refused = client.post("/imports", files=[("files", ("a.srt", SRT)), ("files", ("b.exe", b"x"))])
    assert refused.status_code == 422
    assert client.post("/imports", files={"files": ("a.srt", b"x" * MEGABYTE)}).status_code == 413
    chunks = (b"x" * 1024 for _ in range(2 * 1024))
    form = {"content-type": "multipart/form-data; boundary=b"}
    assert client.post("/imports", content=chunks, headers=form).status_code == 413
    assert not imports.exists()

    def fail(transcript, chunks) -> None:
        raise OSError("no space")

    outcomes = []
    for replace in (index.replace, fail):
        index.replace = replace
        started = client.post("/imports", files={"files": ("a.srt", SRT + str(len(outcomes)))}).json()[0]
        outcomes.append(wait_for_job(client, started["id"])["status"])
    assert outcomes == ["done", "failed"]
    time.sleep(0.1)
    assert list(imports.iterdir()) == []


def test_doctor_lists_every_tool(tmp_path):
    client, _, _ = make_client(tmp_path)
    names = [check["name"] for check in client.get("/doctor").json()]
    assert names == ["yt-dlp", "deno", "ffmpeg"]


def test_remove_deletes_transcript_and_index_rows(tmp_path):
    client, store, index = make_client(tmp_path)
    store.save(Transcript("v1", "T", "", "", "", "ar", TranscriptSource.MANUAL, ()))

    assert client.delete("/videos/v1").status_code == 204
    assert not store.has("v1")
    assert index.deleted == ["v1"]
    assert client.delete("/videos/v1").status_code == 404


def test_workflow_can_be_saved_listed_edited_and_validated(tmp_path):
    client, _, _ = make_client(tmp_path)

    assert client.put("/workflows/small", json=SMALL_WORKFLOW).status_code == 200
    listed = client.get("/workflows").json()
    assert [w["name"] for w in listed] == ["small"]
    assert [i["name"] for i in listed[0]["inputs"]] == ["english", "destination"]

    edited = {**SMALL_WORKFLOW, "title": "Edited"}
    client.put("/workflows/small", json=edited)
    assert client.get("/workflows/small").json()["title"] == "Edited"

    broken = {**SMALL_WORKFLOW, "result": "ghost"}
    response = client.put("/workflows/small", json=broken)
    assert response.status_code == 422 and "never produced" in response.json()["detail"]
    assert client.put("/workflows/other", json=SMALL_WORKFLOW).status_code == 422
    assert client.get("/workflows/ghost").status_code == 404


def test_workflow_run_streams_steps_and_is_kept_in_history(tmp_path):
    client, _, _ = make_client(tmp_path, ['["تيم"]', "نص نهائي"])
    client.put("/workflows/small", json=SMALL_WORKFLOW)

    response = client.post("/workflows/small/runs", json={"inputs": {"english": "hello"}})
    job = wait_for_job(client, response.json()["id"])
    stream = client.get(f"/jobs/{job['id']}/events").text

    assert response.status_code == 202 and job["status"] == "done"
    assert "event: backlog" in stream
    for name in ("run", "step", "result"):
        assert f'"event": "{name}"' in stream
    runs = client.get("/workflow-runs?workflow=small").json()
    assert runs[0]["status"] == "done" and runs[0]["result"] == "نص نهائي"
    assert client.get(f"/workflow-runs/{runs[0]['id']}").json()["steps"][0]["step_id"] == "terms"


def test_workflow_run_rejects_bad_inputs_and_unknown_names(tmp_path):
    client, _, _ = make_client(tmp_path)
    client.put("/workflows/small", json=SMALL_WORKFLOW)

    missing = client.post("/workflows/small/runs", json={"inputs": {}})
    wrong = client.post("/workflows/small/runs", json={"inputs": {"english": "x", "destination": "moon"}})
    assert missing.status_code == 422 and "english" in missing.json()["detail"]
    assert wrong.status_code == 422 and "destination" in wrong.json()["detail"]
    assert client.post("/workflows/ghost/runs", json={"inputs": {}}).status_code == 404
    assert client.get("/workflow-runs/ghost").status_code == 404


def test_deleting_a_workflow_removes_it_and_its_runs(tmp_path):
    client, _, _ = make_client(tmp_path, ['["تيم"]', "نص"])
    client.put("/workflows/small", json=SMALL_WORKFLOW)
    job = client.post("/workflows/small/runs", json={"inputs": {"english": "x"}}).json()
    wait_for_job(client, job["id"])
    assert client.get("/workflow-runs?workflow=small").json()

    assert client.delete("/workflows/small").status_code == 204
    assert client.get("/workflows/small").status_code == 404
    assert client.get("/workflow-runs?workflow=small").json() == []
    assert client.delete("/workflows/small").status_code == 404


def test_each_link_becomes_its_own_job_and_jobs_are_listed(tmp_path):
    client, _, _ = make_client(tmp_path)

    response = client.post(
        "/jobs", json={"kind": "add", "urls": ["https://youtu.be/1", "https://youtu.be/2"]}
    )
    jobs = response.json()

    assert response.status_code == 202
    assert [job["title"] for job in jobs] == ["https://youtu.be/1", "https://youtu.be/2"]
    assert len({job["id"] for job in jobs}) == 2
    for job in jobs:
        wait_for_job(client, job["id"])
    listed = client.get("/jobs").json()
    assert {job["id"] for job in listed} >= {job["id"] for job in jobs}
    assert client.post("/jobs/ghost/cancel").status_code == 404


def test_overview_reports_counts_and_job_activity(tmp_path):
    client, _, _ = make_client(tmp_path)
    client.post("/jobs", json={"kind": "add", "urls": ["https://youtu.be/1"]})

    body = client.get("/overview").json()

    assert body["transcripts"] == 0
    assert body["unindexed"] == 0
    assert body["model"] == "fake"
    assert body["channels"] == []
    assert body["latest"] == []
    assert len(body["active_jobs"]) + len(body["recent_jobs"]) == 1


def test_plan_series_playlist_episode_lifecycle_over_http(tmp_path):
    client, _, _ = make_client(tmp_path)

    series = client.post(
        "/plan/series", json={"title": "AWS", "rules": [{"rule": "own words", "why": "owned"}]}
    ).json()
    playlist = client.post(f"/plan/series/{series['id']}/playlists", json={"name": "Basics"}).json()
    episode = client.post(
        f"/plan/playlists/{playlist['id']}/episodes", json={"title": "What is cloud"}
    ).json()
    client.patch(f"/plan/episodes/{episode['id']}", json={"status": "scripted"})

    listed = client.get("/plan/series").json()
    tree = client.get(f"/plan/series/{series['id']}").json()

    assert listed[0]["episodes"] == 1 and listed[0]["progress"]["scripted"] == 1
    assert tree["playlists"][0]["episodes"][0]["status"] == "scripted"
    assert tree["series"]["rules"][0]["rule"] == "own words"
    assert client.delete(f"/plan/episodes/{episode['id']}").status_code == 204
    assert client.get(f"/plan/series/{series['id']}").json()["progress"]["scripted"] == 0


def test_plan_errors_map_to_404_and_422(tmp_path):
    client, _, _ = make_client(tmp_path)
    assert client.get("/plan/series/ghost").status_code == 404
    assert client.post("/plan/series", json={"title": ""}).status_code == 422
    series = client.post("/plan/series", json={"title": "AWS"}).json()
    assert client.patch(f"/plan/series/{series['id']}", json={"id": "x"}).status_code == 422


def test_resources_are_added_changed_and_listed_with_their_free_form_data(tmp_path):
    client, _, _ = make_client(tmp_path)
    series = client.post("/plan/series", json={"title": "AWS"}).json()
    playlist = client.post(f"/plan/series/{series['id']}/playlists", json={"name": "Basics"}).json()
    episode = client.post(f"/plan/playlists/{playlist['id']}/episodes", json={"title": "One"}).json()

    created = client.post(
        f"/plan/episodes/{episode['id']}/resources",
        json={"title": "IAM docs", "kind": "doc", "url": "https://docs.aws.amazon.com", "data": {"pages": 3}},
    )
    resource = created.json()
    client.patch(f"/plan/resources/{resource['id']}", json={"data": {"pages": 4, "tags": ["iam"]}})

    tree = client.get(f"/plan/series/{series['id']}").json()
    assert created.status_code == 201
    assert tree["resources"][0]["data"] == {"pages": 4, "tags": ["iam"]}
    assert client.delete(f"/plan/resources/{resource['id']}").status_code == 204
    assert client.get(f"/plan/series/{series['id']}").json()["resources"] == []


def test_repeat_reads_come_from_memory_and_a_write_clears_them(tmp_path):
    client, _, _ = make_client(tmp_path)
    assert client.get("/plan/series").headers["x-cache"] == "miss"
    assert client.get("/plan/series").headers["x-cache"] == "hit"
    client.post("/plan/series", json={"title": "Cached"})
    assert client.get("/plan/series").headers["x-cache"] == "miss"


def test_a_stored_video_that_is_not_indexed_still_shows_in_the_library(tmp_path):
    client, store, _ = make_client(tmp_path)
    store.save(
        Transcript("v9", "Waiting", "", "ch", "", "ar", TranscriptSource.MANUAL, (Cue(0.0, 1.0, "x"),))
    )

    listed = client.get("/videos").json()

    assert [(v["video_id"], v["indexed"], v["chunks"]) for v in listed] == [("v9", False, 0)]


def test_translate_starts_a_translate_job_and_rejects_empty_text(tmp_path):
    client, _, _ = make_client(tmp_path)

    started = client.post("/translate", json={"english": "Hello there", "destination": "chat"})

    assert started.status_code == 202
    assert started.json()["kind"] == "translate"
    assert client.post("/translate", json={"english": "  "}).status_code == 422


def test_suggestions_skip_the_current_word_and_say_whether_the_corpus_has_each():
    client, _, _ = make_client(Path("/tmp"))

    response = client.post(
        "/translate/suggest",
        json={"english": "It slows down", "arabic": "بيطول / جدا", "word": "بيطول", "context": "بيطول"},
    )

    words = [item["word"] for item in response.json()]
    assert response.status_code == 200
    assert words == ["يتأخر", "يبطّأ", "يتأجل"]
    assert {item["corpus"] for item in response.json()} <= {"ok", "near", "new"}


def test_a_word_change_is_logged_with_its_context_and_listed_back(tmp_path):
    client, _, _ = make_client(tmp_path)
    change = {
        "job_id": "j1",
        "english": "It slows down",
        "context": "الوقت بيطول",
        "from_word": "بيطول",
        "to_word": "بيتأخر",
        "source": "manual",
        "before_text": "الوقت بيطول / جدا",
        "after_text": "الوقت بيتأخر / جدا",
    }

    created = client.post("/translate/edits", json=change)
    listed = client.get("/translate/edits", params={"job_id": "j1"}).json()

    assert created.status_code == 201
    assert created.json()["id"] and created.json()["created_at"]
    assert [(e["from_word"], e["to_word"], e["source"]) for e in listed] == [("بيطول", "بيتأخر", "manual")]
    assert client.get("/translate/edits", params={"job_id": "other"}).json() == []
    assert client.delete(f"/translate/edits/{created.json()['id']}").status_code == 204
    assert client.delete(f"/translate/edits/{created.json()['id']}").status_code == 404


def test_a_finished_translation_is_kept_in_the_history(tmp_path):
    client, _, _ = make_client(tmp_path)
    started = client.post("/translate", json={"english": "Hello there", "destination": "chat"}).json()

    wait_for_job(client, started["id"])
    history = client.get("/translations").json()

    assert [(item["id"], item["english"], item["destination"]) for item in history] == [
        (started["id"], "Hello there", "chat")
    ]
    assert history[0]["result"].startswith("\u200f")
    assert client.delete(f"/translations/{started['id']}").status_code == 204
    assert client.get("/translations").json() == []


def test_a_failed_job_can_be_retried_as_a_new_job_with_the_same_request(tmp_path):
    client, _, _ = make_client(tmp_path)
    failed = client.post("/jobs", json={"kind": "add", "urls": ["https://youtu.be/1"]}).json()[0]
    wait_for_job(client, failed["id"])

    again = client.post(f"/jobs/{failed['id']}/retry")

    assert again.status_code == 202
    assert again.json()["id"] != failed["id"]
    assert again.json()["kind"] == "add" and again.json()["title"] == failed["title"]
    assert client.post("/jobs/nope/retry").status_code == 404


def test_a_finished_job_is_not_retried(tmp_path):
    client, _, _ = make_client(tmp_path)
    done = client.post("/translate", json={"english": "Hello", "destination": "chat"}).json()
    assert wait_for_job(client, done["id"])["status"] == "done"

    assert client.post(f"/jobs/{done['id']}/retry").status_code == 409


def test_teleprompter_script_saves_by_revision_and_links_to_an_episode(tmp_path):
    client, _, _ = make_client(tmp_path)
    series = client.post("/plan/series", json={"title": "Claude"}).json()
    playlist = client.post(f"/plan/series/{series['id']}/playlists", json={"name": "Basics"}).json()
    episode = client.post(f"/plan/playlists/{playlist['id']}/episodes", json={"title": "Prompts"}).json()

    created = client.post(
        "/teleprompter/scripts",
        json={"slug": "prompts", "title": "Prompts", "lines": ["one", "two"], "episode_id": episode["id"]},
    )
    assert created.status_code == 201
    script = created.json()
    assert (script["revision"], script["cards"], script["episode_id"]) == (1, 2, episode["id"])

    taken = client.post("/teleprompter/scripts", json={"title": "Again", "episode_id": episode["id"]})
    assert taken.status_code == 422

    manifest = {
        **script["manifest"],
        "cards": [*script["manifest"]["cards"], {"scene": 1, "label": "3", "text": "x"}],
    }
    saved = client.put("/teleprompter/scripts/prompts", json={"manifest": manifest, "revision": 1}).json()
    assert (saved["revision"], saved["cards"]) == (2, 3)
    stale = client.put("/teleprompter/scripts/prompts", json={"manifest": manifest, "revision": 1})
    assert stale.status_code == 409

    found = client.get("/teleprompter/scripts", params={"episode_id": episode["id"]}).json()
    assert [(item["slug"], item["episode_title"]) for item in found] == [("prompts", "Prompts")]
    unlinked = client.put("/teleprompter/scripts/prompts/episode", json={"episode_id": None}).json()
    assert unlinked["episode_id"] is None
    assert client.get("/teleprompter/scripts", params={"episode_id": episode["id"]}).json() == []

    assert client.delete("/teleprompter/scripts/prompts").status_code == 204
    assert client.get("/teleprompter/scripts/prompts").status_code == 404


def test_jobs_refuse_links_that_are_not_youtube(tmp_path: Path):
    client, _, _ = make_client(tmp_path)
    for link in ("--config-locations=/tmp/x.srt", "file:///etc/passwd", "https://youtube.com.evil.example/x"):
        assert client.post("/jobs", json={"kind": "add", "urls": [link]}).status_code == 422


def test_requests_from_other_sites_are_refused(tmp_path: Path):
    client, _, _ = make_client(tmp_path)
    for header in ("host", "x-forwarded-host"):
        assert client.get("/options", headers={header: "evil.example:3551"}).status_code == 403
    assert client.get("/options", headers={"origin": "https://evil.example"}).status_code == 403
    assert client.get("/options", headers={"origin": "http://localhost:3550"}).status_code == 403
    same_app = {"origin": "http://localhost:3550", "x-forwarded-host": "localhost:3550"}
    assert client.get("/options", headers=same_app).status_code == 200
    for malformed in ("//[", "["):
        assert client.get("/options", headers={"host": malformed}).status_code == 403
    assert client.get("/options", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert client.get("/options", headers={"sec-fetch-site": "same-origin"}).status_code == 200
