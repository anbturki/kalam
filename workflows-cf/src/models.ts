export const EMBED_MODELS = ["bge-m3", "qwen3-0.6b"] as const;
export type EmbedModel = (typeof EMBED_MODELS)[number];

export type EmbedModelSpec = { ai: string; tag: string; field: "text" | "documents" };

export const EMBED_SPECS: Record<EmbedModel, EmbedModelSpec> = {
  "bge-m3": { ai: "@cf/baai/bge-m3", tag: "cf-bge-m3", field: "text" },
  "qwen3-0.6b": { ai: "@cf/qwen/qwen3-embedding-0.6b", tag: "cf-qwen3-0.6b", field: "documents" },
};

export function isEmbedModel(value: string): value is EmbedModel {
  return (EMBED_MODELS as readonly string[]).includes(value);
}
