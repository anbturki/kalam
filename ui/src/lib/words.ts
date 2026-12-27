export const PAUSE = "/";

const EDGE = /^([\s\u200f\u2066-\u2069«»"'(\[]*)([\s\S]*?)([\s\u200f\u2066-\u2069«»"'.,:;!?\u060c\u061f)\]]*)$/;

export type Piece = { lead: string; core: string; trail: string };

export function splitText(text: string): string[] {
  return text.split(/(\s+)/);
}

export function isEditable(part: string): boolean {
  return part.trim() !== "" && part.trim() !== PAUSE && piece(part).core !== "";
}

export function piece(part: string): Piece {
  const match = EDGE.exec(part);
  return { lead: match?.[1] ?? "", core: match?.[2] ?? part, trail: match?.[3] ?? "" };
}

export function replaceCore(part: string, word: string): string {
  const { lead, trail } = piece(part);
  return `${lead}${word}${trail}`;
}

export function phraseAround(parts: string[], index: number): string {
  let from = index;
  while (from > 0 && parts[from - 1]?.trim() !== PAUSE) from -= 1;
  let to = index;
  while (to < parts.length - 1 && parts[to + 1]?.trim() !== PAUSE) to += 1;
  return parts
    .slice(from, to + 1)
    .join("")
    .trim();
}
