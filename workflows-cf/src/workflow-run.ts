import { WorkflowEntrypoint, type WorkflowEvent, type WorkflowStep } from "cloudflare:workers";
import { NonRetryableError } from "cloudflare:workflows";

import { connect, type Sql } from "./db";
import { STEP_KIND, readDefinition, type Definition, type StepDef } from "./definition";
import { classify, coverageData, coverageSummary, distinctForms, tokens } from "./domain/coverage";
import { glossaryLines, matchingEntries, replaceWhole } from "./domain/glossary";
import { applyDirection, asText, isDestination, parseJsonList, renderTemplate, type Context } from "./domain/template";
import type { Env, RunParams } from "./env";
import { EVENT, JOB_STATUS, emit, setProgress, setStatus } from "./jobs";
import { complete } from "./llm";
import { phraseHits, stemKnown, wordCounts } from "./lexicon";
import { RUN_STATUS, createRun, finishRun, recordStep } from "./runs";

const STEP_CONFIG = { retries: { limit: 3, delay: "15 seconds", backoff: "exponential" }, timeout: "15 minutes" } as const;
const SETUP_CONFIG = { retries: { limit: 5, delay: "5 seconds", backoff: "exponential" }, timeout: "2 minutes" } as const;
const MS_PER_SECOND = 1000;
const SNIPPET_LENGTH = 140;

type StepResult = { value: string | string[]; dataJson: string; seconds: number };

async function runStep(env: Env, sql: Sql, step: StepDef, context: Context): Promise<{ value: string | string[]; data: unknown }> {
  if (step.kind === STEP_KIND.LLM) {
    const text = await complete(env, {
      system: renderTemplate(step.system, context),
      prompt: renderTemplate(step.prompt, context),
      model: step.model ?? env.LLM_MODEL,
      temperature: step.temperature,
      maxTokens: step.maxTokens,
      reasoningEffort: step.reasoningEffort,
    });
    return { value: step.parse === "json_list" ? parseJsonList(text) : text, data: null };
  }
  if (step.kind === STEP_KIND.FIND) {
    const source = context[step.phrases] ?? "";
    const phrases = Array.isArray(source) ? source : [source];
    const lines: string[] = [];
    const data: unknown[] = [];
    for (const phrase of phrases) {
      const hits = await phraseHits(sql, phrase, step.limit);
      lines.push(`${hits.phrase}: ${hits.total} (own ${hits.own}, reference ${hits.reference})`);
      for (const sample of hits.samples) lines.push(`  [${sample.collection}] ${sample.text.slice(0, SNIPPET_LENGTH)}`);
      data.push({ phrase: hits.phrase, total: hits.total, own: hits.own, reference: hits.reference });
    }
    return { value: lines.join("\n"), data };
  }
  if (step.kind === STEP_KIND.COVER) {
    const words = tokens(asText(context[step.text] ?? ""));
    const forms = distinctForms(words);
    const [counts, stems] = await Promise.all([wordCounts(sql, forms), stemKnown(sql, forms)]);
    const data = coverageData(words.map((word) => classify(word, counts, stems)));
    return { value: coverageSummary(data), data };
  }
  if (step.kind === STEP_KIND.DIRECTION) {
    const destination = asText(context[step.destination] ?? "");
    if (!isDestination(destination)) throw new NonRetryableError(`unknown destination ${destination}`);
    return { value: applyDirection(asText(context[step.text] ?? ""), destination), data: null };
  }
  if (step.kind === STEP_KIND.GLOSSARY) {
    const found = matchingEntries(asText(context[step.text] ?? ""), step.entries);
    return { value: glossaryLines(found), data: found.map(({ term, say, sense }) => ({ term, say, sense })) };
  }
  if (step.kind === STEP_KIND.NORMALIZE) {
    let text = asText(context[step.text] ?? "");
    const changes: unknown[] = [];
    for (const rule of step.rules) {
      const replaced = replaceWhole(text, rule.from, rule.to);
      text = replaced.text;
      if (replaced.count > 0) changes.push({ from: rule.from, to: rule.to, count: replaced.count });
    }
    return { value: text, data: changes };
  }
  throw new NonRetryableError(`unknown step kind ${step.kind}`);
}

function startContext(definition: Definition, inputs: Record<string, string>): Context {
  const context: Context = {};
  for (const spec of definition.inputs) {
    const value = inputs[spec.name] ?? spec.default;
    if (value === "") throw new NonRetryableError(`input '${spec.name}' is required`);
    context[spec.name] = value;
  }
  return context;
}

function readParams(payload: unknown): RunParams {
  const value: unknown = typeof payload === "string" ? JSON.parse(payload) : payload;
  const { jobId, workflow, inputs } = (value ?? {}) as Partial<RunParams>;
  if (!jobId || !workflow) throw new NonRetryableError("the instance needs a job id and a workflow name");
  return { jobId, workflow, inputs: inputs ?? {} };
}

function stepEvent(step: StepDef, index: number, total: number, status: string, extra: Record<string, unknown> = {}) {
  return { event: "step", step_id: step.id, kind: step.kind, index, total, status, ...extra };
}

export class RunWorkflow extends WorkflowEntrypoint<Env, RunParams> {
  override async run(event: WorkflowEvent<RunParams>, step: WorkflowStep): Promise<string> {
    const { jobId, workflow, inputs } = readParams(event.payload);
    const sql = connect(this.env);
    let current: StepDef | null = null;

    try {
      await step.do("start", SETUP_CONFIG, async () => {
        await setStatus(sql, jobId, JOB_STATUS.RUNNING);
        await createRun(sql, jobId, workflow, inputs);
        await emit(sql, jobId, { event: "run", run_id: jobId, workflow }, null, "run");
      });
      const definition = await step.do("load definition", SETUP_CONFIG, async () => {
        const [row] = await sql`select definition from workflows where name = ${workflow}`;
        if (!row) throw new NonRetryableError(`workflow '${workflow}' does not exist`);
        return readDefinition(row.definition as Record<string, unknown>);
      });

      const context = startContext(definition, inputs);
      const total = definition.steps.length;
      for (const [position, def] of definition.steps.entries()) {
        current = def;
        const index = position + 1;
        const result = await step.do(`${index} ${def.id}`, STEP_CONFIG, async (): Promise<StepResult> => {
          await emit(sql, jobId, stepEvent(def, index, total, "running"), null, `running ${def.id}`);
          const started = Date.now();
          const { value, data } = await runStep(this.env, sql, def, context);
          const seconds = Math.round((Date.now() - started) / (MS_PER_SECOND / 10)) / 10;
          const output = asText(value);
          await emit(sql, jobId, stepEvent(def, index, total, "done", { output, data, seconds }), { done: index, total }, `done ${def.id}`);
          await recordStep(sql, jobId, { step_id: def.id, kind: def.kind, status: "done", output, data, seconds });
          return { value, dataJson: JSON.stringify(data ?? null), seconds };
        });
        context[def.output] = result.value;
      }

      const final = asText(context[definition.result] ?? "");
      await step.do("finish", SETUP_CONFIG, async () => {
        await emit(sql, jobId, { event: "result", workflow, result: final }, null, "result");
        await finishRun(sql, jobId, RUN_STATUS.DONE, final);
        await setStatus(sql, jobId, JOB_STATUS.DONE);
        await setProgress(sql, jobId, { done: total, total });
      });
      return final;
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      await step.do("fail", SETUP_CONFIG, async () => {
        if (current) {
          await emit(sql, jobId, stepEvent(current, 0, 0, "failed", { error: message }), null, `failed ${current.id}`);
          await recordStep(sql, jobId, { step_id: current.id, kind: current.kind, status: "failed", error: message });
        }
        await emit(sql, jobId, { event: EVENT.ERROR, message }, null, "error");
        await finishRun(sql, jobId, RUN_STATUS.FAILED, null);
        await setStatus(sql, jobId, JOB_STATUS.FAILED, message);
      });
      throw error;
    } finally {
      await sql.end({ timeout: 5 });
    }
  }
}
