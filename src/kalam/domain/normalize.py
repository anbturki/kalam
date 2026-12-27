import re
import unicodedata

ARABIC_DIACRITICS_AND_TATWEEL = re.compile("[ـً-ْ]")
ALEF_VARIANTS = str.maketrans({"آ": "ا", "أ": "ا", "إ": "ا"})
DOTLESS_YEH = str.maketrans({"ى": "ي"})
TEH_MARBUTA = str.maketrans({"ة": "ه"})
EASTERN_DIGITS = str.maketrans(
    {chr(0x0660 + i): str(i) for i in range(10)} | {chr(0x06F0 + i): str(i) for i in range(10)}
)
NOT_WORD_OR_SPACE = re.compile(r"[^\w\s]", re.UNICODE)
WHITESPACE = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Search key: the Lucene ArabicNormalizer folds plus digits, case and punctuation.

    Display text is never normalized; only this key is indexed and embedded.
    """
    folded = unicodedata.normalize("NFKC", text)
    folded = ARABIC_DIACRITICS_AND_TATWEEL.sub("", folded)
    folded = folded.translate(ALEF_VARIANTS).translate(DOTLESS_YEH).translate(TEH_MARBUTA)
    folded = folded.translate(EASTERN_DIGITS).lower()
    return WHITESPACE.sub(" ", NOT_WORD_OR_SPACE.sub(" ", folded)).strip()
