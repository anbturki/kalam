import type { GlossaryEntry, Replacement } from "./domain/glossary";

export const STEP_KIND = { LLM: "llm", FIND: "corpus_find", COVER: "corpus_cover", DIRECTION: "direction", GLOSSARY: "glossary", NORMALIZE: "normalize" } as const;

export type InputSpec = { name: string; default: string };

export type StepDef = {
  id: string;
  kind: string;
  output: string;
  prompt: string;
  system: string;
  model: string | null;
  temperature: number;
  maxTokens: number;
  reasoningEffort: string | null;
  parse: string;
  phrases: string;
  limit: number;
  text: string;
  destination: string;
  entries: GlossaryEntry[];
  rules: Replacement[];
};

export type Definition = { name: string; inputs: InputSpec[]; steps: StepDef[]; result: string };

const DEFAULT_TEMPERATURE = 0.3;
const DEFAULT_MAX_TOKENS = 4000;
const DEFAULT_FIND_LIMIT = 2;

type Raw = Record<string, unknown>;

function text(value: unknown, fallback = ""): string {
  return typeof value === "string" ? value : fallback;
}

function number(value: unknown, fallback: number): number {
  return typeof value === "number" ? value : fallback;
}

function list(value: unknown): Raw[] {
  return Array.isArray(value) ? (value as Raw[]) : [];
}

function readEntry(raw: Raw): GlossaryEntry {
  const aliases = Array.isArray(raw.aliases) ? raw.aliases.map(String) : [];
  return { term: text(raw.term), say: text(raw.say), sense: text(raw.sense), aliases };
}

function readStep(raw: Raw): StepDef {
  const id = text(raw.id);
  return {
    id,
    kind: text(raw.kind),
    output: text(raw.output, id),
    prompt: text(raw.prompt),
    system: text(raw.system),
    model: typeof raw.model === "string" ? raw.model : null,
    temperature: number(raw.temperature, DEFAULT_TEMPERATURE),
    maxTokens: number(raw.max_tokens, DEFAULT_MAX_TOKENS),
    reasoningEffort: typeof raw.reasoning_effort === "string" ? raw.reasoning_effort : null,
    parse: text(raw.parse, "text"),
    phrases: text(raw.phrases),
    limit: number(raw.limit, DEFAULT_FIND_LIMIT),
    text: text(raw.text),
    destination: text(raw.destination),
    entries: list(raw.entries).map(readEntry),
    rules: list(raw.rules).map((rule) => ({ from: text(rule.from), to: text(rule.to) })),
  };
}

export function readDefinition(raw: Raw): Definition {
  const steps = Array.isArray(raw.steps) ? (raw.steps as Raw[]).map(readStep) : [];
  const inputs = Array.isArray(raw.inputs)
    ? (raw.inputs as Raw[]).map((input) => ({ name: text(input.name), default: text(input.default) }))
    : [];
  return { name: text(raw.name), inputs, steps, result: text(raw.result) };
}
