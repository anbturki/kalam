import { normalize } from "./normalize";

export const DIRECTION_MARKS = /[‏⁧⁩]/g;
const ATTACHED_PREFIXES = "وفبلك";
const ARTICLE = "ال";
const MIN_OK_COUNT = 2;
const MIN_STEM_LENGTH = 2;

export const WORD_STATUS = { OK: "ok", NEAR: "near", MISSING: "missing" } as const;
export type WordStatus = (typeof WORD_STATUS)[keyof typeof WORD_STATUS];

export type WordCoverage = { word: string; status: WordStatus; count: number };

export function tokens(draft: string): string[] {
  const words = normalize(draft.replace(DIRECTION_MARKS, "")).split(" ");
  return words.filter((word) => word !== "");
}

function withoutPrefix(word: string): string {
  const first = word[0];
  if (word.length > MIN_STEM_LENGTH && first !== undefined && ATTACHED_PREFIXES.includes(first)) return word.slice(1);
  return word;
}

export function withoutArticle(word: string): string {
  if (word.startsWith(ARTICLE) && word.length > ARTICLE.length + 1) return word.slice(ARTICLE.length);
  return word;
}

export function forms(word: string): string[] {
  const stripped = withoutPrefix(word);
  return [...new Set([word, stripped, withoutArticle(stripped)])];
}

export function distinctForms(words: string[]): string[] {
  return [...new Set(words.flatMap(forms))].sort();
}

export function classify(word: string, counts: Map<string, number>, stemKnown: Set<string>): WordCoverage {
  const wordForms = forms(word);
  const seen = wordForms.reduce((sum, form) => sum + (counts.get(form) ?? 0), 0);
  if (seen >= MIN_OK_COUNT) return { word, status: WORD_STATUS.OK, count: seen };
  if (wordForms.some((form) => stemKnown.has(form))) return { word, status: WORD_STATUS.NEAR, count: seen };
  return { word, status: WORD_STATUS.MISSING, count: seen };
}

function escapeRegex(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\-]/g, "\\$&");
}

export function phraseKeyPattern(phraseKey: string): string {
  const parts = phraseKey.split(" ").map((word) => `[${ATTACHED_PREFIXES}]?(?:${ARTICLE})?${escapeRegex(withoutArticle(word))}`);
  return `(^| )${parts.join(" ")}( |$)`;
}

export type CoverageData = {
  total: number;
  ok: number;
  near: number;
  missing: number;
  near_words: string[];
  missing_words: string[];
};

export function coverageData(words: WordCoverage[]): CoverageData {
  const count = (status: WordStatus) => words.filter((word) => word.status === status).length;
  const unique = (status: WordStatus) => [...new Set(words.filter((word) => word.status === status).map((word) => word.word))].sort();
  return {
    total: words.length,
    ok: count(WORD_STATUS.OK),
    near: count(WORD_STATUS.NEAR),
    missing: count(WORD_STATUS.MISSING),
    near_words: unique(WORD_STATUS.NEAR),
    missing_words: unique(WORD_STATUS.MISSING),
  };
}

export function coverageSummary(data: CoverageData): string {
  const share = data.total ? Math.round((100 * data.ok) / data.total) : 0;
  const lines = [`ok ${data.ok}/${data.total} (${share}%), near ${data.near}, missing ${data.missing}`];
  if (data.missing_words.length) lines.push(`missing: ${data.missing_words.join(" ")}`);
  if (data.near_words.length) lines.push(`near: ${data.near_words.join(" ")}`);
  return lines.join("\n");
}
