import { WorkflowEntrypoint, type WorkflowEvent, type WorkflowStep } from "cloudflare:workers";
import { NonRetryableError } from "cloudflare:workflows";

import { connect, type Sql } from "./db";
import { toBase64, windowCues, type Cue, type WindowResult } from "./domain/cues";
import type { Env, TranscribeParams } from "./env";
import { EVENT, JOB_STATUS, emit, setProgress, setStatus, type Progress } from "./jobs";

const WHISPER_MODEL = "@cf/openai/whisper-large-v3-turbo";
const STEP_RETRIES = { limit: 5, delay: "10 seconds", backoff: "exponential" } as const;
const STEP_CONFIG = { retries: STEP_RETRIES, timeout: "10 minutes" } as const;
const SOURCE_WHISPER = "whisper";
const OUTCOME = { STORED: "stored", FAILED: "failed" } as const;

function readParams(payload: unknown): TranscribeParams {
  const value: unknown = typeof payload === "string" ? JSON.parse(payload) : payload;
  const params = (value ?? {}) as Partial<TranscribeParams>;
  if (!params.jobId || !params.videoId || !params.keys?.length) {
    throw new NonRetryableError("the instance is missing its job id, video id or audio windows");
  }
  return params as TranscribeParams;
}

function isWindowResult(value: unknown): value is WindowResult {
  const result = value as Partial<WindowResult> | null;
  return Array.isArray(result?.segments) && typeof result?.duration === "number";
}

async function transcribeWindow(env: Env, key: string, language: string): Promise<WindowResult> {
  const object = await env.MEDIA.get(key);
  if (!object) throw new NonRetryableError(`audio window ${key} is not in the bucket`);
  const audio = toBase64(new Uint8Array(await object.arrayBuffer()));
  const raw: unknown = await env.AI.run(WHISPER_MODEL as keyof AiModels, { audio, language } as never);
  const info = (raw as { transcription_info?: { duration?: number } }).transcription_info;
  const segments = (raw as { segments?: unknown }).segments;
  const result = { segments: Array.isArray(segments) ? segments : [], duration: info?.duration ?? 0 };
  if (!isWindowResult(result)) throw new Error(`${WHISPER_MODEL} returned an unexpected shape`);
  return result;
}

async function saveTranscript(sql: Sql, params: TranscribeParams, cues: Cue[]): Promise<void> {
  await sql`
    insert into transcripts (video_id, title, url, channel, upload_date, language, source, collection, cues)
    values (${params.videoId}, ${params.title}, ${params.url}, ${params.channel}, ${params.uploadDate},
      ${params.language}, ${SOURCE_WHISPER}, ${params.collection}, ${sql.json(cues)})
    on conflict (video_id) do update set title = excluded.title, url = excluded.url,
      channel = excluded.channel, upload_date = excluded.upload_date, language = excluded.language,
      source = excluded.source, collection = excluded.collection, cues = excluded.cues`;
}

export class TranscribeWorkflow extends WorkflowEntrypoint<Env, TranscribeParams> {
  override async run(event: WorkflowEvent<TranscribeParams>, step: WorkflowStep): Promise<number> {
    const params = readParams(event.payload);
    const { jobId, keys } = params;
    const sql = connect(this.env);

    try {
      await step.do("start", STEP_CONFIG, () => setStatus(sql, jobId, JOB_STATUS.RUNNING));
      const cues: Cue[] = [];
      let offset = 0;

      for (const [index, key] of keys.entries()) {
        const result = await step.do(`window ${index}`, STEP_CONFIG, () =>
          transcribeWindow(this.env, key, params.language),
        );
        cues.push(...windowCues(result, offset));
        offset += result.duration;
        const progress: Progress = { done: index + 1, total: keys.length };
        await step.do(`progress ${index}`, STEP_CONFIG, () => setProgress(sql, jobId, progress));
      }

      await step.do("finish", STEP_CONFIG, async () => {
        const stored = cues.length > 0;
        if (stored) await saveTranscript(sql, params, cues);
        await emit(
          sql,
          jobId,
          {
            event: EVENT.VIDEO,
            outcome: stored ? OUTCOME.STORED : OUTCOME.FAILED,
            source: stored ? SOURCE_WHISPER : null,
            video_id: params.videoId,
            title: params.title,
          },
          { done: keys.length, total: keys.length },
          "video",
        );
        await setStatus(sql, jobId, stored ? JOB_STATUS.DONE : JOB_STATUS.FAILED, stored ? null : "no speech found");
      });
      await step.do("clean up", STEP_CONFIG, () => this.env.MEDIA.delete(keys));
      return cues.length;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      await step.do("fail", STEP_CONFIG, async () => {
        await emit(sql, jobId, { event: EVENT.ERROR, message }, null, "error");
        await setStatus(sql, jobId, JOB_STATUS.FAILED, message);
      });
      throw error;
    } finally {
      await sql.end({ timeout: 5 });
    }
  }
}
