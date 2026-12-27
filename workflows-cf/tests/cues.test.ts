import { expect, test } from "bun:test";

import { toBase64, windowCues } from "../src/domain/cues";

test("window cues are shifted by the offset and blank text is dropped", () => {
  const cues = windowCues(
    { duration: 120, segments: [{ start: 1, end: 2, text: " hello " }, { start: 3, end: 4, text: "  " }] },
    120,
  );
  expect(cues).toEqual([{ start: 121, end: 122, text: "hello" }]);
});

test("base64 matches the platform encoder on large input", () => {
  const bytes = new Uint8Array(100_000).map((_, index) => index % 251);
  expect(toBase64(bytes)).toBe(Buffer.from(bytes).toString("base64"));
});
