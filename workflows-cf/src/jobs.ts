import type { Sql } from "./db";

export const JOB_STATUS = {
  QUEUED: "queued",
  RUNNING: "running",
  DONE: "done",
  FAILED: "failed",
  CANCELLED: "cancelled",
} as const;
export type JobStatus = (typeof JOB_STATUS)[keyof typeof JOB_STATUS];

export const EVENT = { EMBEDDED: "embedded", VIDEO: "video", ERROR: "error" } as const;

export type Progress = { done: number; total: number };

const STEP_KEY_CONSTRAINT = "job_events_job_step_key";

export async function setStatus(sql: Sql, jobId: string, status: JobStatus, error: string | null = null): Promise<void> {
  if (status === JOB_STATUS.RUNNING) {
    await sql`update jobs set status = ${status}, started_at = coalesce(started_at, now()) where id = ${jobId}`;
    return;
  }
  await sql`update jobs set status = ${status}, finished_at = now(), error = coalesce(${error}, error) where id = ${jobId}`;
}

export async function setProgress(sql: Sql, jobId: string, progress: Progress): Promise<void> {
  await sql`update jobs set progress = ${sql.json({ ...progress })} where id = ${jobId}`;
}

export async function emit(
  sql: Sql,
  jobId: string,
  data: Record<string, unknown>,
  progress: Progress | null,
  stepKey: string | null,
): Promise<void> {
  await sql.begin(async (tx) => {
    const [row] = await tx`select event_count from jobs where id = ${jobId} for update`;
    if (!row) throw new Error(`job ${jobId} not found`);
    const seq = Number(row.event_count);
    const inserted = await tx`
      insert into job_events (job_id, seq, step_key, data)
      values (${jobId}, ${seq}, ${stepKey}, ${tx.json(JSON.parse(JSON.stringify(data)))})
      on conflict on constraint ${tx(STEP_KEY_CONSTRAINT)} do nothing
      returning id`;
    if (inserted.length === 0) return;
    if (progress) {
      await tx`update jobs set event_count = ${seq + 1}, progress = ${tx.json({ ...progress })} where id = ${jobId}`;
    } else {
      await tx`update jobs set event_count = ${seq + 1} where id = ${jobId}`;
    }
  });
}
