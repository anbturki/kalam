import { diffWords } from "diff";

export const DIFF_KIND = { SAME: "same", ADDED: "added", REMOVED: "removed" } as const;
export type DiffKind = (typeof DIFF_KIND)[keyof typeof DIFF_KIND];

export type DiffSegment = { text: string; kind: DiffKind };

const SEGMENTER_LOCALE = "ar";

function kindOf(change: { added?: boolean; removed?: boolean }): DiffKind {
  if (change.added) return DIFF_KIND.ADDED;
  if (change.removed) return DIFF_KIND.REMOVED;
  return DIFF_KIND.SAME;
}

export function wordDiff(before: string, after: string): DiffSegment[] {
  const intlSegmenter = new Intl.Segmenter(SEGMENTER_LOCALE, { granularity: "word" });
  return diffWords(before, after, { intlSegmenter }).map((change) => ({ text: change.value, kind: kindOf(change) }));
}

export function changeCounts(segments: readonly DiffSegment[]): { added: number; removed: number } {
  const words = (kind: DiffKind) =>
    segments.filter((segment) => segment.kind === kind).reduce((sum, segment) => sum + segment.text.trim().split(/\s+/).filter(Boolean).length, 0);
  return { added: words(DIFF_KIND.ADDED), removed: words(DIFF_KIND.REMOVED) };
}
