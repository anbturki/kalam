export type Cue = { start: number; end: number; text: string };

export type Segment = { start: number; end: number; text: string };

export type WindowResult = { segments: Segment[]; duration: number };

export function windowCues(result: WindowResult, offset: number): Cue[] {
  return result.segments
    .map((segment) => ({ start: offset + segment.start, end: offset + segment.end, text: segment.text.trim() }))
    .filter((cue) => cue.text !== "");
}

export function toBase64(bytes: Uint8Array): string {
  const chunk = 0x8000;
  let binary = "";
  for (let index = 0; index < bytes.length; index += chunk) {
    binary += String.fromCharCode(...bytes.subarray(index, index + chunk));
  }
  return btoa(binary);
}
