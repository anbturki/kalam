import ipaddress
import re
from collections.abc import Sequence
from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from kalam.config import LOCAL_HOSTS

HOST_HEADERS = ("host", "x-forwarded-host")
CLIENT_HEADERS = ("x-forwarded-for", "x-real-ip", "cf-connecting-ip", "true-client-ip")
FORWARDED_HEADER = "forwarded"
FORWARDED_FOR = re.compile(r'for\s*=\s*("[^"]*"|[^;,\s]*)', re.IGNORECASE)
FETCH_SITE_HEADER = "sec-fetch-site"
BROWSER_RULES = {
    "Content-Security-Policy": "frame-ancestors 'none'",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
}
OTHER_SITES = ("cross-site", "same-site")


def hostname(address: str) -> str | None:
    try:
        return urlsplit(address.strip()).hostname
    except ValueError:
        return None


def every_value(headers: Headers, names: Sequence[str]) -> list[str]:
    lines = [line for name in names for line in headers.getlist(name)]
    return [part.strip() for line in lines for part in line.split(",") if part.strip()]


def callers(headers: Headers) -> list[str | None]:
    hosts = [hostname(f"//{value}") for value in every_value(headers, HOST_HEADERS)]
    return [*hosts, *(hostname(origin) for origin in headers.getlist("origin"))]


def is_another_local_app(headers: Headers) -> bool:
    """Every program on this computer is called localhost, so there the port has to match as well."""
    places = [value.lower() for value in every_value(headers, HOST_HEADERS)]
    return any(
        hostname(origin) in LOCAL_HOSTS and origin.lower().partition("://")[2] not in places
        for origin in headers.getlist("origin")
    )


def is_near(text: str) -> bool:
    """Whether a client address is on this computer or its private network. Anything unreadable is not."""
    address = text.strip().strip('"')
    bracketed = re.fullmatch(r"\[([^\]]*)\](:\d+)?", address)
    if bracketed:
        address = bracketed[1]
    elif address.count(":") == 1:
        address = address.partition(":")[0]
    try:
        found = ipaddress.ip_address(address)
    except ValueError:
        return False
    mapped = found.ipv4_mapped if isinstance(found, ipaddress.IPv6Address) else None
    return not (mapped or found).is_global


def came_from_elsewhere(headers: Headers) -> bool:
    clients = every_value(headers, CLIENT_HEADERS)
    for line in headers.getlist(FORWARDED_HEADER):
        clients += FORWARDED_FOR.findall(line) or [line]
    return not all(is_near(client) for client in clients)


class KnownHostsMiddleware:
    """Refuses requests that a web page on another site sends to this server, which has no accounts of its own.
    local_only also refuses what a tunnel or proxy brings in from the internet under the name localhost."""

    def __init__(self, app: ASGIApp, allowed: Sequence[str], local_only: bool = False) -> None:
        self.app = app
        self.allowed = frozenset(allowed)
        self.local_only = local_only

    def refusal(self, headers: Headers) -> str | None:
        if not self.allowed.issuperset(callers(headers)):
            return "unknown host or origin"
        if is_another_local_app(headers):
            return "refused: sent by another app on this computer"
        if any(site in OTHER_SITES for site in headers.getlist(FETCH_SITE_HEADER)):
            return "refused: sent by another website"
        if self.local_only and came_from_elsewhere(headers):
            return "refused: set a public host name and protection with kalam setup"
        return None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        reason = self.refusal(Headers(scope=scope)) if scope["type"] == "http" else None
        if reason:
            await PlainTextResponse(reason, status_code=403)(scope, receive, send)
            return
        await self.app(scope, receive, send)


class BrowserRulesMiddleware:
    """No page may show this server in a frame, and no browser may guess the type of an answer."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def with_rules(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(BROWSER_RULES)
            await send(message)

        await self.app(scope, receive, with_rules)
