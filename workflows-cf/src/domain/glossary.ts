export type GlossaryEntry = { term: string; say: string; sense: string; aliases: string[] };
export type Replacement = { from: string; to: string };

export const NO_GLOSSARY_TERMS = "(no glossary terms in this text)";

const WORD_CHARACTER = /[\p{L}\p{N}_]/u;

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function boundaryPattern(word: string): RegExp {
  const first = word.charAt(0);
  const last = word.charAt(word.length - 1);
  const start = WORD_CHARACTER.test(first) ? "(?<![\\p{L}\\p{N}_])" : "";
  const end = WORD_CHARACTER.test(last) ? "(?![\\p{L}\\p{N}_])" : "";
  return new RegExp(`${start}${escapeRegExp(word)}${end}`, "gu");
}

export function matchingEntries(text: string, entries: GlossaryEntry[]): GlossaryEntry[] {
  const lowered = text.toLowerCase();
  return entries.filter((entry) =>
    [entry.term, ...entry.aliases].some((name) => boundaryPattern(name.toLowerCase()).test(lowered)),
  );
}

export function glossaryLines(found: GlossaryEntry[]): string {
  if (found.length === 0) return NO_GLOSSARY_TERMS;
  return found.map((entry) => `${entry.term} -> ${entry.say}${entry.sense ? ` (${entry.sense})` : ""}`).join("\n");
}

export function replaceWhole(text: string, from: string, to: string): { text: string; count: number } {
  let count = 0;
  const replaced = text.replace(boundaryPattern(from), () => {
    count += 1;
    return to;
  });
  return { text: replaced, count };
}
