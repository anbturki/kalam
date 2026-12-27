export const TEXT_DIR = { RTL: "rtl", LTR: "ltr" } as const;
export type TextDir = (typeof TEXT_DIR)[keyof typeof TEXT_DIR];

const ARABIC = /[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]/;

// dir="auto" follows the first strong letter, so "Claude بيساطة" would lay out left to right.
export function textDir(text: string): TextDir {
  return ARABIC.test(text) ? TEXT_DIR.RTL : TEXT_DIR.LTR;
}
