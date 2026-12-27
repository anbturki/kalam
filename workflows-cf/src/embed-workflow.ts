import { WorkflowEntrypoint, type WorkflowEvent, type WorkflowStep } from "cloudflare:workers";
import { NonRetryableError } from "cloudflare:workflows";

import { connect, type Sql } from "./db";
import type { EmbedParams, Env } from "./env";
import { EVENT, JOB_STATUS, emit, setProgress, setStatus, type Progress } from "./jobs";
import { EMBED_SPECS, isEmbedModel, type EmbedModelSpec } from "./models";

const BATCH = 32;
const STEP_RETRIES = { limit: 5, delay: "10 seconds", backoff: "exponential" } as const;
const STEP_TIMEOUT = "5 minutes";
const MS_PER_SECOND = 1000;
const STEP_CONFIG = { retries: STEP_RETRIES, timeout: STEP_TIMEOUT } as const;

type Pending = { id: string; text: string };

async function pendingCount(sql: Sql, tag: string): Promise<number> {
  const [row] = await sql`
    select count(*)::int as n from chunks c
    where not exists (select 1 from chunk_embeddings e where e.chunk_id = c.id and e.model = ${tag})`;
  return Number(row?.n ?? 0);
}

async function pendingBatch(sql: Sql, tag: string): Promise<Pending[]> {
  const rows = await sql`
    select c.id::text as id, c.text from chunks c
    where not exists (select 1 from chunk_embeddings e where e.chunk_id = c.id and e.model = ${tag})
    order by c.id limit ${BATCH}`;
  return rows.map((row) => ({ id: String(row.id), text: String(row.text) }));
}

function isMatrix(value: unknown): value is number[][] {
  return Array.isArray(value) && value.every((row) => Array.isArray(row));
}

function normalize(vector: number[]): number[] {
  const norm = Math.sqrt(vector.reduce((sum, component) => sum + component * component, 0));
  return vector.map((component) => component / norm);
}

async function embedTexts(env: Env, spec: EmbedModelSpec, texts: string[]): Promise<number[][]> {
  const result: unknown = await env.AI.run(spec.ai as keyof AiModels, { [spec.field]: texts } as never);
  const data = (result as { data?: unknown }).data;
  if (!isMatrix(data) || data.length !== texts.length) throw new Error(`${spec.ai} returned an unexpected shape`);
  return data.map(normalize);
}

async function save(sql: Sql, tag: string, rows: Pending[], vectors: number[][]): Promise<void> {
  const payload = rows.map((row, index) => ({ id: row.id, v: `[${(vectors[index] ?? []).join(",")}]` }));
  await sql`
    insert into chunk_embeddings (chunk_id, model, embedding)
    select e.id::bigint, ${tag}, e.v::halfvec
    from jsonb_to_recordset(${sql.json(payload)}) as e(id text, v text)
    on conflict (chunk_id, model) do update set embedding = excluded.embedding`;
}

function readParams(payload: unknown): EmbedParams {
  const value: unknown = typeof payload === "string" ? JSON.parse(payload) : payload;
  const { jobId, model } = (value ?? {}) as Partial<EmbedParams>;
  if (!jobId) throw new NonRetryableError("the instance has no job id");
  return { jobId, model: model ?? "" };
}

export class EmbedWorkflow extends WorkflowEntrypoint<Env, EmbedParams> {
  override async run(event: WorkflowEvent<EmbedParams>, step: WorkflowStep): Promise<number> {
    const { jobId, model } = readParams(event.payload);
    const sql = connect(this.env);
    const started = Date.now();

    try {
      if (!isEmbedModel(model)) throw new NonRetryableError(`unknown embedding model ${model}`);
      const spec = EMBED_SPECS[model];
      await step.do("start", STEP_CONFIG, () => setStatus(sql, jobId, JOB_STATUS.RUNNING));
      const total = await step.do("count pending", STEP_CONFIG, () => pendingCount(sql, spec.tag));
      let done = 0;

      for (let index = 0; done < total; index += 1) {
        const embedded = await step.do(`batch ${index}`, STEP_CONFIG, async () => {
          const rows = await pendingBatch(sql, spec.tag);
          if (rows.length === 0) return 0;
          await save(sql, spec.tag, rows, await embedTexts(this.env, spec, rows.map((row) => row.text)));
          return rows.length;
        });
        if (embedded === 0) break;
        done += embedded;
        const progress: Progress = { done, total };
        await step.do(`progress ${index}`, STEP_CONFIG, () => setProgress(sql, jobId, progress));
      }

      const seconds = Math.round((Date.now() - started) / MS_PER_SECOND);
      await step.do("finish", STEP_CONFIG, async () => {
        await emit(sql, jobId, { event: EVENT.EMBEDDED, model: spec.tag, chunks: done, seconds }, { done, total }, "embedded");
        await setStatus(sql, jobId, JOB_STATUS.DONE);
      });
      return done;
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
