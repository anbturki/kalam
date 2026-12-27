export const API_BASE = "/backend";

export const SEARCH_MODES = ["hybrid", "vector", "keyword"] as const;
export type SearchMode = (typeof SEARCH_MODES)[number];

export const EMBED_MODELS = ["bge-m3", "qwen3-0.6b"] as const;
export type EmbedModel = (typeof EMBED_MODELS)[number];

export const EXPORT_FORMATS = ["md", "srt"] as const;
export type ExportFormat = (typeof EXPORT_FORMATS)[number];

export const JOB_KINDS = ["sync", "add", "index", "embed", "eval", "import", "workflow", "transcribe", "translate"] as const;
export type JobKind = (typeof JOB_KINDS)[number];
export const JOB_KIND = { INDEX: "index", EMBED: "embed", IMPORT: "import" } as const satisfies Record<string, JobKind>;

export const JOB_STATUS = {
  QUEUED: "queued",
  RUNNING: "running",
  DONE: "done",
  FAILED: "failed",
  CANCELLED: "cancelled",
} as const;
export type JobStatus = (typeof JOB_STATUS)[keyof typeof JOB_STATUS];

export const JOB_EVENT = {
  RESUMED: "resumed",
  LISTING: "listing",
  LISTED: "listed",
  FETCHING: "fetching",
  VIDEO: "video",
  INDEXING: "indexing",
  INDEXED: "indexed",
  EMBEDDING: "embedding",
  EMBEDDED: "embedded",
  SCORES: "scores",
  RUN: "run",
  STEP: "step",
  TOOL: "tool",
  RESULT: "result",
  ERROR: "error",
} as const;

export const STEP_STATUS = {
  RUNNING: "running",
  DONE: "done",
  FAILED: "failed",
} as const;
export type StepStatus = (typeof STEP_STATUS)[keyof typeof STEP_STATUS];

export const STEP_KIND = { LLM: "llm", FIND: "corpus_find", COVER: "corpus_cover", DIRECTION: "direction",
  GLOSSARY: "glossary",
  NORMALIZE: "normalize",
} as const;

export const INPUT_TYPE = { TEXT: "text", CHOICE: "choice" } as const;

export const DESTINATIONS = ["doc", "teleprompter", "repo", "chat"] as const;
export type Destination = (typeof DESTINATIONS)[number];
export const RUN_HISTORY_LIMIT = 50;
export const RUN_PAGE_SIZES = [10, 25, 50] as const;
export const JOB_EVENT_NAMES = Object.values(JOB_EVENT);

export const STREAM_END_EVENT = "end";
export const CONCURRENCY_OPTIONS = ["1", "2", "4", "8"] as const;
export type Concurrency = (typeof CONCURRENCY_OPTIONS)[number];
export const LANGUAGE_LABELS = {
  ar: "Arabic",
  en: "English",
  fr: "French",
  de: "German",
  hi: "Hindi",
  id: "Indonesian",
  it: "Italian",
  ja: "Japanese",
  ko: "Korean",
  fa: "Persian",
  pt: "Portuguese",
  ru: "Russian",
  es: "Spanish",
  tr: "Turkish",
  ur: "Urdu",
} as const;
export type Language = keyof typeof LANGUAGE_LABELS;
export const LANGUAGES = Object.keys(LANGUAGE_LABELS) as Language[];
export const DEFAULT_LANGUAGE: Language = "ar";
export const DEFAULT_MODE: SearchMode = "hybrid";
export const DEFAULT_MODEL: EmbedModel = "bge-m3";
export const RESULT_LIMIT = 10;
