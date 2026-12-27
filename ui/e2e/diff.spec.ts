import { expect, test } from "@playwright/test";

import { changeCounts, DIFF_KIND, wordDiff } from "../src/lib/diff";

test("an Arabic edit is diffed by word, not by letter", () => {
  const segments = wordDiff("ده مشروع جديد خالص", "ده مشروع كبير خالص");
  const removed = segments.filter((segment) => segment.kind === DIFF_KIND.REMOVED).map((segment) => segment.text.trim());
  const added = segments.filter((segment) => segment.kind === DIFF_KIND.ADDED).map((segment) => segment.text.trim());
  expect(removed).toEqual(["جديد"]);
  expect(added).toEqual(["كبير"]);
  expect(changeCounts(segments)).toEqual({ added: 1, removed: 1 });
});

test("identical text has no changes", () => {
  expect(changeCounts(wordDiff("same words", "same words"))).toEqual({ added: 0, removed: 0 });
});
