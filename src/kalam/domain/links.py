from urllib.parse import urlsplit

WEB_SCHEMES = ("http", "https")
YOUTUBE_DOMAINS = ("youtube.com", "youtu.be", "youtube-nocookie.com")


class InvalidLinkError(ValueError):
    pass


def youtube_link(text: str) -> str:
    link = text.strip()
    parts = urlsplit(link)
    host = (parts.hostname or "").lower()
    known = any(host == domain or host.endswith(f".{domain}") for domain in YOUTUBE_DOMAINS)
    if parts.scheme not in WEB_SCHEMES or not known:
        raise InvalidLinkError(f"not a YouTube link: {text}")
    return link
