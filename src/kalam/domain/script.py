ARABIC_RANGE = ("؀", "ۿ")


def has_arabic(text: str) -> bool:
    low, high = ARABIC_RANGE
    return any(low <= char <= high for char in text)
