import type { Sql } from "./db";

export const RUN_STATUS = { RUNNING: "running", DONE: "done", FAILED: "failed" } as const;
type RunStatus = (typeof RUN_STATUS)[keyof typeof RUN_STATUS];

export type StepRecord = Record<string, unknown> & { step_id: string };

export async function createRun(sql: Sql, runId: string, workflow: string, inputs: Record<string, string>): Promise<void> {
  await sql`
    insert into workflow_runs (id, workflow, inputs, status, steps)
    values (${runId}, ${workflow}, ${sql.json(inputs)}, ${RUN_STATUS.RUNNING}, '[]'::jsonb)
    on conflict (id) do nothing`;
}

export async function recordStep(sql: Sql, runId: string, record: StepRecord): Promise<void> {
  await sql`
    update workflow_runs
    set steps = coalesce((select jsonb_agg(e) from jsonb_array_elements(steps) e where e->>'step_id' <> ${record.step_id}), '[]'::jsonb)
      || ${sql.json([JSON.parse(JSON.stringify(record))])}
    where id = ${runId}`;
}

export async function finishRun(sql: Sql, runId: string, status: RunStatus, result: string | null): Promise<void> {
  await sql`update workflow_runs set status = ${status}, result = ${result} where id = ${runId}`;
}
