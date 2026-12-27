import {
  API_BASE,
  JOB_EVENT,
  type EmbedModel,
  type ExportFormat,
  type JobKind,
  type JobStatus,
  type Language,
  type SearchMode,
  type StepStatus,
} from "@/lib/constants";

export type Passage = {
  video_id: string;
  title: string;
  start: number;
  end: number;
  text: string;
  url: string;
};

export type Video = {
  video_id: string;
  title: string;
  channel: string;
  upload_date: string;
  source: string;
  language: string;
  chunks: number;
  words: number;
  indexed: boolean;
};

export type OverviewCount = { channel: string; videos: number };

export type Overview = {
  transcripts: number;
  videos: number;
  chunks: number;
  words: number;
  unindexed: number;
  embedded: number;
  model: string;
  sources: Record<string, number>;
  languages: Record<string, number>;
  channels: OverviewCount[];
  latest: Video[];
  active_jobs: Job[];
  recent_jobs: Job[];
  runs: RunRecord[];
  workflows: number;
};

export type Stats = { transcripts: number; videos: number; chunks: number; words: number };

export type Cue = { start: number; end: number; text: string };

export type Transcript = {
  video_id: string;
  title: string;
  url: string;
  language: string;
  source: string;
  cues: Cue[];
};

export type JobProgress = { done?: number; total?: number };

export type JobLive = {
  stage: string | null;
  percent: number | null;
  position: number | null;
  of: number | null;
  videos_per_minute: number | null;
  eta_seconds: number | null;
  last_event_at: number | null;
};

export type Job = {
  id: string;
  kind: JobKind;
  status: JobStatus;
  title: string;
  progress: JobProgress;
  error: string | null;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
  events: number;
  live: JobLive | null;
};

export type ScoreRow = { name: string; recall_at_5: number; recall_at_10: number; ndcg_at_10: number };

export type StepRow = {
  step_id: string;
  kind: string;
  status: StepStatus;
  index?: number;
  total?: number;
  output?: string;
  seconds?: number;
  error?: string;
};

export type WorkflowInput = { name: string; label: string; type: string; options: string[]; default: string };

export type WorkflowSummary = {
  name: string;
  title: string;
  description: string;
  inputs: WorkflowInput[];
  steps: { id: string; kind: string }[];
};

export type RunRecord = {
  id: string;
  workflow: string;
  inputs: Record<string, string>;
  status: string;
  steps: StepRow[];
  result: string | null;
  created_at: string;
};

export type ListedVideo = { id: string; title: string; duration: number | null; views: number | null };

export type ListedChannel = { url: string; title: string; channel: string; handle: string; videos: ListedVideo[] };

export type Suggestion = { word: string; note: string; corpus: string };

export type SuggestRequest = { english: string; arabic: string; word: string; context: string };

export type EditSource = "suggestion" | "manual";

export type WordEdit = {
  job_id: string;
  english: string;
  context: string;
  from_word: string;
  to_word: string;
  source: EditSource;
  before_text: string;
  after_text: string;
};

export type Translation = { id: string; english: string; destination: string; result: string; created_at: string };

type JobEventBody =
  | { event: typeof JOB_EVENT.RESUMED }
  | { event: typeof JOB_EVENT.LISTING; url: string }
  | ({ event: typeof JOB_EVENT.LISTED; count: number; stored?: string[] } & ListedChannel)
  | {
      event: typeof JOB_EVENT.FETCHING;
      video_id: string;
      index: number;
      total: number;
      stage: string;
      percent?: number | null;
    }
  | {
      event: typeof JOB_EVENT.VIDEO;
      outcome: string;
      source: string | null;
      video_id: string;
      title: string;
      error: string | null;
      index: number;
      total: number;
    }
  | { event: typeof JOB_EVENT.INDEXING; done: number; total: number }
  | { event: typeof JOB_EVENT.INDEXED; transcripts: number }
  | { event: typeof JOB_EVENT.EMBEDDING; done: number; total: number }
  | { event: typeof JOB_EVENT.EMBEDDED; model: string; chunks: number; seconds: number }
  | { event: typeof JOB_EVENT.SCORES; label: string; queries: number; rows: ScoreRow[] }
  | ({ event: typeof JOB_EVENT.STEP } & StepRow)
  | { event: typeof JOB_EVENT.TOOL; name: string; arguments: Record<string, unknown>; summary: string }
  | { event: typeof JOB_EVENT.RUN; run_id: string; workflow: string }
  | { event: typeof JOB_EVENT.RESULT; workflow: string; result: string }
  | { event: typeof JOB_EVENT.ERROR; message: string };

export type JobEvent = JobEventBody & { at?: number };

export type JobSnapshot = { events: JobEvent[]; cursor: number };

export type Options = { default_model: EmbedModel; default_language: Language; default_videos_at_once: number; max_upload_mb: number };

export type Check = { name: string; ok: boolean; detail: string };

export type JobRequest = {
  kind: JobKind;
  urls?: string[];
  language?: Language;
  whisper?: boolean;
  own?: boolean;
  concurrency?: number;
  model?: EmbedModel;
  mode?: SearchMode;
};

export class ApiError extends Error {}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new ApiError(body.detail ?? `request failed (${response.status})`);
  }
  return (await response.json()) as T;
}

export async function requestEmpty(path: string, init?: RequestInit): Promise<void> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as { detail?: string };
    throw new ApiError(body.detail ?? `request failed (${response.status})`);
  }
}

export function exportUrl(videoId: string, format: ExportFormat): string {
  return `${API_BASE}/videos/${encodeURIComponent(videoId)}/export?format=${format}`;
}

export function jobEventsUrl(jobId: string, after?: number): string {
  const query = after === undefined ? "" : `?after=${after}`;
  return `${API_BASE}/jobs/${jobId}/events${query}`;
}

export const api = {
  stats: () => request<Stats>("/stats"),
  overview: () => request<Overview>("/overview"),
  videos: () => request<Video[]>("/videos"),
  transcript: (videoId: string) => request<Transcript>(`/videos/${encodeURIComponent(videoId)}`),
  search: (q: string, mode: SearchMode, model: EmbedModel, limit: number) =>
    request<Passage[]>(`/search?${new URLSearchParams({ q, mode, model, limit: String(limit) })}`),
  similar: (videoId: string, second: number, model: EmbedModel, limit: number) =>
    request<Passage[]>(
      `/similar?${new URLSearchParams({ video_id: videoId, second: String(second), model, limit: String(limit) })}`,
    ),
  startJob: (body: JobRequest) =>
    request<Job[]>("/jobs", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    }),
  jobs: () => request<Job[]>("/jobs"),
  job: (jobId: string) => request<Job>(`/jobs/${jobId}`),
  snapshot: (jobId: string) => request<JobSnapshot>(`/jobs/${jobId}/snapshot`),
  retryJob: (jobId: string) => request<Job>(`/jobs/${jobId}/retry`, { method: "POST" }),
  cancelJob: (jobId: string) => request<Job>(`/jobs/${jobId}/cancel`, { method: "POST" }),
  removeVideo: async (videoId: string) => {
    const response = await fetch(`${API_BASE}/videos/${encodeURIComponent(videoId)}`, { method: "DELETE" });
    if (!response.ok) throw new ApiError(`could not remove (${response.status})`);
  },
  workflows: () => request<WorkflowSummary[]>("/workflows"),
  workflow: (name: string) => request<Record<string, unknown>>(`/workflows/${encodeURIComponent(name)}`),
  saveWorkflow: (name: string, definition: Record<string, unknown>) =>
    request<Record<string, unknown>>(`/workflows/${encodeURIComponent(name)}`, {
      method: "PUT",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(definition),
    }),
  translate: (english: string, destination: string) =>
    request<Job>("/translate", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ english, destination }),
    }),
  translations: (limit: number) => request<Translation[]>(`/translations?limit=${limit}`),
  editsFor: (jobId: string) =>
    request<(WordEdit & { id: string; created_at: string })[]>(`/translate/edits?${new URLSearchParams({ job_id: jobId })}`),
  suggestWords: (body: SuggestRequest) =>
    request<Suggestion[]>("/translate/suggest", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    }),
  logEdit: (body: WordEdit) =>
    request<WordEdit & { id: string }>("/translate/edits", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    }),
  startWorkflow: (name: string, inputs: Record<string, string>) =>
    request<Job>(`/workflows/${encodeURIComponent(name)}/runs`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ inputs }),
    }),
  runs: (workflow: string | null, limit: number) => {
    const query = new URLSearchParams({ limit: String(limit) });
    if (workflow) query.set("workflow", workflow);
    return request<RunRecord[]>(`/workflow-runs?${query}`);
  },
  run: (id: string) => request<RunRecord>(`/workflow-runs/${encodeURIComponent(id)}`),
  options: () => request<Options>("/options"),
  doctor: () => request<Check[]>("/doctor"),
  importFiles: (files: File[], language: Language, title: string, model: EmbedModel) => {
    const body = new FormData();
    for (const file of files) body.append("files", file);
    body.append("language", language);
    body.append("model", model);
    if (title !== "") body.append("title", title);
    return request<Job[]>("/imports", { method: "POST", body });
  },
};
