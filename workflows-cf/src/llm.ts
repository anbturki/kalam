import type { Env } from "./env";

export type LlmRequest = {
  system: string;
  prompt: string;
  model: string;
  temperature: number;
  maxTokens: number;
  reasoningEffort: string | null;
};

type ChatResponse = { choices?: { message?: { content?: string | null }; finish_reason?: string }[]; errors?: { message?: string }[] };

const API_BASE = "https://api.cloudflare.com/client/v4/accounts";

export async function complete(env: Env, request: LlmRequest): Promise<string> {
  const messages = [
    ...(request.system ? [{ role: "system", content: request.system }] : []),
    { role: "user", content: request.prompt },
  ];
  const response = await fetch(`${API_BASE}/${env.CLOUDFLARE_ACCOUNT_ID}/ai/v1/chat/completions`, {
    method: "POST",
    headers: { Authorization: `Bearer ${env.CLOUDFLARE_API_TOKEN}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      model: request.model,
      messages,
      temperature: request.temperature,
      max_tokens: request.maxTokens,
      ...(request.reasoningEffort ? { reasoning_effort: request.reasoningEffort } : {}),
    }),
  });
  const body = (await response.json()) as ChatResponse;
  if (!response.ok) throw new Error(`${request.model} answered ${response.status}: ${body.errors?.[0]?.message ?? "no detail"}`);
  const text = (body.choices?.[0]?.message?.content ?? "").trim();
  if (!text) throw new Error(`${request.model} returned no text; its reasoning may have used all ${request.maxTokens} tokens`);
  if (body.choices?.[0]?.finish_reason === "length") {
    throw new Error(`${request.model} stopped at the ${request.maxTokens} token limit after ${text.length} characters`);
  }
  return text;
}
