const DIACRITICS_AND_TATWEEL = /[ـً-ْ]/g;
const EASTERN_ARABIC_DIGIT_ZERO = 0x0660;
const EXTENDED_ARABIC_DIGIT_ZERO = 0x06f0;
const NOT_WORD_OR_SPACE = /[^\p{L}\p{N}_\s]/gu;
const WHITESPACE = /\s+/g;
const DIGIT_COUNT = 10;

const LETTER_FOLDS: Readonly<Record<string, string>> = {
  "آ": "ا",
  "أ": "ا",
  "إ": "ا",
  "ى": "ي",
  "ة": "ه",
};

function foldDigit(character: string): string {
  const code = character.codePointAt(0) ?? 0;
  for (const zero of [EASTERN_ARABIC_DIGIT_ZERO, EXTENDED_ARABIC_DIGIT_ZERO]) {
    if (code >= zero && code < zero + DIGIT_COUNT) return String(code - zero);
  }
  return character;
}

export function normalize(text: string): string {
  const folded = text
    .normalize("NFKC")
    .replace(DIACRITICS_AND_TATWEEL, "")
    .replace(/[آأإىة]/g, (letter) => LETTER_FOLDS[letter] ?? letter)
    .replace(/[٠-٩۰-۹]/g, foldDigit)
    .toLowerCase();
  return folded.replace(NOT_WORD_OR_SPACE, " ").replace(WHITESPACE, " ").trim();
}
