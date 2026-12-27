export interface Env {
  AI: Ai;
  MEDIA: R2Bucket;
  HYPERDRIVE: Hyperdrive;
  LLM_MODEL: string;
  CLOUDFLARE_ACCOUNT_ID: string;
  CLOUDFLARE_API_TOKEN: string;
}

export type EmbedParams = { jobId: string; model: string };

export type RunParams = { jobId: string; workflow: string; inputs: Record<string, string> };

export type TranscribeParams = {
  jobId: string;
  videoId: string;
  title: string;
  url: string;
  channel: string;
  uploadDate: string;
  language: string;
  collection: string;
  keys: string[];
};
