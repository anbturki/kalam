import { DIRECTION_MARKS } from "./coverage";

export type Context = Record<string, string | string[]>;

const PLACEHOLDER = /\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}/g;
const PARAGRAPH_BREAK = /\n\s*\n/;
const RLM = "‏";
const RLI = "⁧";
const PDI = "⁩";

export const DESTINATION = { DOC: "doc", TELEPROMPTER: "teleprompter", REPO: "repo", CHAT: "chat" } as const;
export type Destination = (typeof DESTINATION)[keyof typeof DESTINATION];

export function asText(value: string | string[]): string {
  return Array.isArray(value) ? value.join("\n") : value;
}

export function renderTemplate(template: string, context: Context): string {
  return template.replace(PLACEHOLDER, (_match, name: string) => {
    const value = context[name];
    if (value === undefined) throw new Error(`variable '${name}' is not set`);
    return asText(value);
  });
}

export function parseJsonList(text: string): string[] {
  const start = text.indexOf("[");
  const end = text.lastIndexOf("]");
  if (start === -1 || end <= start) throw new Error("expected a JSON list of strings");
  const items: unknown = JSON.parse(text.slice(start, end + 1));
  if (!Array.isArray(items)) throw new Error("expected a JSON list of strings");
  return items.map((item) => String(item).trim()).filter((item) => item !== "");
}

function stripMarks(text: string): string {
  return text.replace(DIRECTION_MARKS, "").trim();
}

export function isDestination(value: string): value is Destination {
  return (Object.values(DESTINATION) as string[]).includes(value);
}

export function applyDirection(text: string, destination: Destination): string {
  const blocks = text
    .trim()
    .split(PARAGRAPH_BREAK)
    .map(stripMarks)
    .filter((block) => block !== "");
  if (destination === DESTINATION.TELEPROMPTER) return blocks.join("\n\n");
  if (destination === DESTINATION.DOC) return blocks.map((block) => `${RLI}${block}${PDI}`).join("\n\n");
  return blocks.map((block) => `${RLM}${block}`).join("\n\n");
}
