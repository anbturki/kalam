import { STEP_KIND, INPUT_TYPE } from "@/lib/constants";

export const FIELD_TYPE = { TEXT: "text", LONG: "long", NUMBER: "number", CHOICE: "choice", VARIABLE: "variable", JSON: "json" } as const;
export type FieldType = (typeof FIELD_TYPE)[keyof typeof FIELD_TYPE];

export type FieldSpec = { name: string; label: string; type: FieldType; options?: readonly string[]; optional?: boolean };

export const REASONING_EFFORTS = ["low", "medium", "high"] as const;
export const PARSE_MODES = ["text", "json_list"] as const;
export const DESTINATIONS = ["doc", "teleprompter", "repo", "chat"] as const;

export type StepKind = (typeof STEP_KIND)[keyof typeof STEP_KIND];

export const STEP_FIELDS: Record<StepKind, readonly FieldSpec[]> = {
  [STEP_KIND.LLM]: [
    { name: "prompt", label: "Prompt", type: FIELD_TYPE.LONG },
    { name: "system", label: "System prompt", type: FIELD_TYPE.LONG, optional: true },
    { name: "reasoning_effort", label: "Reasoning effort", type: FIELD_TYPE.CHOICE, options: REASONING_EFFORTS, optional: true },
    { name: "parse", label: "Output", type: FIELD_TYPE.CHOICE, options: PARSE_MODES, optional: true },
    { name: "max_tokens", label: "Max tokens", type: FIELD_TYPE.NUMBER, optional: true },
    { name: "temperature", label: "Temperature", type: FIELD_TYPE.NUMBER, optional: true },
    { name: "model", label: "Model override", type: FIELD_TYPE.TEXT, optional: true },
  ],
  [STEP_KIND.FIND]: [
    { name: "phrases", label: "Phrases from", type: FIELD_TYPE.VARIABLE },
    { name: "limit", label: "Context lines per phrase", type: FIELD_TYPE.NUMBER, optional: true },
  ],
  [STEP_KIND.COVER]: [{ name: "text", label: "Text to check", type: FIELD_TYPE.VARIABLE }],
  [STEP_KIND.DIRECTION]: [
    { name: "text", label: "Text to mark", type: FIELD_TYPE.VARIABLE },
    { name: "destination", label: "Destination from", type: FIELD_TYPE.VARIABLE },
  ],
  [STEP_KIND.GLOSSARY]: [
    { name: "text", label: "Text to scan for terms", type: FIELD_TYPE.VARIABLE },
    { name: "entries", label: "Terms (JSON: term, say, sense, aliases)", type: FIELD_TYPE.JSON },
  ],
  [STEP_KIND.NORMALIZE]: [
    { name: "text", label: "Text to clean", type: FIELD_TYPE.VARIABLE },
    { name: "rules", label: "Replacements (JSON: from, to)", type: FIELD_TYPE.JSON },
  ],
};

export const STEP_KIND_LABEL: Record<StepKind, string> = {
  [STEP_KIND.LLM]: "Model prompt",
  [STEP_KIND.FIND]: "Corpus lookup",
  [STEP_KIND.COVER]: "Word coverage",
  [STEP_KIND.DIRECTION]: "Direction marks",
  [STEP_KIND.GLOSSARY]: "Glossary terms",
  [STEP_KIND.NORMALIZE]: "Spelling cleanup",
};

export type InputType = (typeof INPUT_TYPE)[keyof typeof INPUT_TYPE];

export type InputDef = { name: string; label: string; type: InputType; options?: string[]; default?: string };
export type StepDef = { id: string; kind: StepKind } & Record<string, unknown>;

export type Definition = {
  name: string;
  title: string;
  description: string;
  inputs: InputDef[];
  steps: StepDef[];
  result: string;
} & Record<string, unknown>;

const STEP_KINDS: readonly string[] = Object.values(STEP_KIND);

function isStepKind(value: unknown): value is StepKind {
  return typeof value === "string" && STEP_KINDS.includes(value);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function parseDefinition(raw: Record<string, unknown> | null): Definition | null {
  if (!raw || typeof raw.name !== "string" || !Array.isArray(raw.steps)) return null;
  const steps = raw.steps.filter(isRecord).filter((step): step is StepDef => typeof step.id === "string" && isStepKind(step.kind));
  const inputs = Array.isArray(raw.inputs) ? raw.inputs.filter(isRecord).filter((input): input is InputDef => typeof input.name === "string") : [];
  return {
    ...raw,
    name: raw.name,
    title: typeof raw.title === "string" ? raw.title : raw.name,
    description: typeof raw.description === "string" ? raw.description : "",
    inputs,
    steps,
    result: typeof raw.result === "string" ? raw.result : "",
  };
}

export function outputOf(step: StepDef): string {
  return typeof step.output === "string" ? step.output : step.id;
}

export function variablesBefore(definition: Definition, index: number): string[] {
  return [...definition.inputs.map((input) => input.name), ...definition.steps.slice(0, index).map(outputOf)];
}

export function uniqueId(base: string, taken: readonly string[]): string {
  if (!taken.includes(base)) return base;
  let suffix = 2;
  while (taken.includes(`${base}_${suffix}`)) suffix += 1;
  return `${base}_${suffix}`;
}

export function newStep(kind: StepKind, definition: Definition): StepDef {
  const id = uniqueId(kind === STEP_KIND.LLM ? "prompt" : kind.replace("corpus_", ""), definition.steps.map((step) => step.id));
  const variables = variablesBefore(definition, definition.steps.length);
  const first = variables[0] ?? "";
  switch (kind) {
    case STEP_KIND.LLM:
      return { id, kind, prompt: first ? `{{${first}}}` : "" };
    case STEP_KIND.FIND:
      return { id, kind, phrases: first };
    case STEP_KIND.COVER:
      return { id, kind, text: first };
    case STEP_KIND.DIRECTION:
      return { id, kind, text: first, destination: first };
    case STEP_KIND.GLOSSARY:
      return { id, kind, text: first, entries: [] };
    case STEP_KIND.NORMALIZE:
      return { id, kind, text: first, rules: [] };
  }
}
