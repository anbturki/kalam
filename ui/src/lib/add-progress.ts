import type { JobEvent, ListedChannel } from "@/lib/api";
import { JOB_EVENT } from "@/lib/constants";

export const VIDEO_STATE = {
  WAITING: "waiting",
  ACTIVE: "active",
  STORED: "stored",
  SKIPPED: "skipped",
  NO_CAPTIONS: "no-captions",
  UNAVAILABLE: "unavailable",
  FAILED: "failed",
} as const;
export type VideoState = (typeof VIDEO_STATE)[keyof typeof VIDEO_STATE];

export const STAGE = {
  INFO: "info",
  CAPTIONS: "captions",
  AUDIO: "audio",
  TRANSCRIBING: "transcribing",
  SAVING: "saving",
} as const;
export type Stage = (typeof STAGE)[keyof typeof STAGE];

export const STAGE_LABEL: Record<string, string> = {
  [STAGE.INFO]: "Reading video details",
  [STAGE.CAPTIONS]: "Downloading captions",
  [STAGE.AUDIO]: "Downloading audio",
  [STAGE.TRANSCRIBING]: "Transcribing with Whisper",
  [STAGE.SAVING]: "Saving transcript",
};

export type VideoRow = {
  id: string;
  title: string;
  duration: number | null;
  state: VideoState;
  stage: string | null;
  percent: number | null;
  source: string | null;
  error: string | null;
  finishedAt: number | null;
};

export type Batch = Omit<ListedChannel, "videos"> & { rows: VideoRow[]; listed: boolean };

export type Counts = Record<VideoState, number>;

export function countStates(rows: VideoRow[]): Counts {
  const counts: Counts = { waiting: 0, active: 0, stored: 0, skipped: 0, "no-captions": 0, unavailable: 0, failed: 0 };
  for (const row of rows) counts[row.state] += 1;
  return counts;
}

export function isFinished(state: VideoState): boolean {
  return state !== VIDEO_STATE.WAITING && state !== VIDEO_STATE.ACTIVE;
}

function toState(outcome: string): VideoState {
  switch (outcome) {
    case VIDEO_STATE.STORED:
    case VIDEO_STATE.SKIPPED:
    case VIDEO_STATE.NO_CAPTIONS:
    case VIDEO_STATE.UNAVAILABLE:
      return outcome;
    default:
      return VIDEO_STATE.FAILED;
  }
}

export function buildBatches(events: JobEvent[]): Batch[] {
  const batches: Batch[] = [];
  const index = new Map<string, VideoRow>();
  let current: Batch | undefined;
  for (const event of events) {
    if (event.event === JOB_EVENT.RESUMED) current = undefined;
    if (event.event === JOB_EVENT.LISTING) {
      current = batches.find((batch) => batch.url === event.url);
      if (!current) {
        current = { url: event.url, title: "", channel: "", handle: "", rows: [], listed: false };
        batches.push(current);
      }
    }
    const batch = current;
    if (!batch) continue;
    if (event.event === JOB_EVENT.LISTED) {
      batch.title = event.title;
      batch.channel = event.channel;
      batch.handle = event.handle;
      batch.listed = true;
      const stored = new Set(event.stored ?? []);
      const earlier = new Map(batch.rows.map((row) => [row.id, row]));
      batch.rows = event.videos.map((video) => {
        const before = earlier.get(video.id);
        if (before && isFinished(before.state)) return { ...before, stage: null, percent: null };
        return {
          id: video.id,
          title: video.title,
          duration: video.duration,
          state: stored.has(video.id) ? VIDEO_STATE.SKIPPED : VIDEO_STATE.WAITING,
          stage: null,
          percent: null,
          source: null,
          error: null,
          finishedAt: null,
        };
      });
      index.clear();
      for (const row of batch.rows) index.set(row.id, row);
    }
    if (event.event === JOB_EVENT.FETCHING) {
      const row = index.get(event.video_id);
      if (row && !isFinished(row.state)) Object.assign(row, { state: VIDEO_STATE.ACTIVE, stage: event.stage, percent: event.percent ?? null });
    }
    if (event.event === JOB_EVENT.VIDEO) {
      const row = index.get(event.video_id);
      if (row) Object.assign(row, { state: toState(event.outcome), stage: null, percent: null, source: event.source, error: event.error, finishedAt: event.at ? event.at * 1000 : null });
    }
  }
  return batches;
}

export function totalDuration(rows: VideoRow[]): number {
  return rows.reduce((sum, row) => sum + (row.duration ?? 0), 0);
}

const RATE_WINDOW = 20;
const MIN_RATE_SAMPLES = 3;

function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 0 ? (sorted[middle - 1] + sorted[middle]) / 2 : sorted[middle];
}

export function estimateRemainingSeconds(rows: VideoRow[]): number | null {
  const counts = countStates(rows);
  const remaining = counts.waiting + counts.active;
  const finishes = rows
    .filter((row) => (row.state === VIDEO_STATE.STORED || row.state === VIDEO_STATE.NO_CAPTIONS || row.state === VIDEO_STATE.FAILED) && row.finishedAt !== null)
    .map((row) => row.finishedAt as number)
    .sort((a, b) => a - b)
    .slice(-RATE_WINDOW);
  if (remaining === 0 || finishes.length < MIN_RATE_SAMPLES) return null;
  const gaps = finishes.slice(1).map((time, index) => (time - finishes[index]) / 1000);
  return median(gaps) * remaining;
}
