import asyncio
import time
from collections import OrderedDict
from dataclasses import dataclass

from starlette.types import ASGIApp, Message, Receive, Scope, Send

CACHED_PREFIXES = (
    "/overview",
    "/stats",
    "/videos",
    "/search",
    "/similar",
    "/plan",
    "/workflows",
    "/workflow-runs",
    "/options",
)
UNCACHED_SUFFIXES = ("/events", "/export")
FRESH_SECONDS = 5.0
STALE_SECONDS = 600.0
MAX_ENTRIES = 256
MAX_ENTRY_BYTES = 4 * 1024 * 1024
SAFE_METHODS = {"GET", "HEAD"}


@dataclass(frozen=True)
class Entry:
    status: int
    headers: list[tuple[bytes, bytes]]
    body: bytes
    stored_at: float


class ReadCacheMiddleware:
    """Serves repeat reads from memory while a refresh runs; any write clears it."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.entries: OrderedDict[str, Entry] = OrderedDict()
        self.refreshing: set[str] = set()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if scope["method"] not in SAFE_METHODS:
            self.entries.clear()
            await self.app(scope, receive, send)
            return
        if not self.cacheable(scope):
            await self.app(scope, receive, send)
            return
        key = f"{scope['path']}?{scope['query_string'].decode('latin-1')}"
        entry = self.entries.get(key)
        age = time.monotonic() - entry.stored_at if entry else STALE_SECONDS
        if entry and age < FRESH_SECONDS:
            await self.replay(entry, "hit", send)
            return
        if entry and age < STALE_SECONDS:
            self.refresh_later(key, scope)
            await self.replay(entry, "stale", send)
            return
        fetched = await self.fetch(scope)
        self.keep(key, fetched)
        await self.replay(fetched, "miss", send)

    def keep(self, key: str, entry: Entry) -> None:
        if entry.status != 200 or len(entry.body) > MAX_ENTRY_BYTES:
            return
        self.entries[key] = entry
        self.entries.move_to_end(key)
        while len(self.entries) > MAX_ENTRIES:
            self.entries.popitem(last=False)

    def cacheable(self, scope: Scope) -> bool:
        path = scope["path"]
        return path.startswith(CACHED_PREFIXES) and not path.endswith(UNCACHED_SUFFIXES)

    async def fetch(self, scope: Scope) -> Entry:
        status = 500
        headers: list[tuple[bytes, bytes]] = []
        chunks: list[bytes] = []

        async def receive() -> Message:
            return {"type": "http.request", "body": b"", "more_body": False}

        async def capture(message: Message) -> None:
            nonlocal status, headers
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = [(k, v) for k, v in message["headers"] if k.lower() != b"content-length"]
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        await self.app(scope, receive, capture)
        return Entry(status, headers, b"".join(chunks), time.monotonic())

    def refresh_later(self, key: str, scope: Scope) -> None:
        if key in self.refreshing:
            return
        self.refreshing.add(key)

        async def refresh() -> None:
            try:
                fetched = await self.fetch(scope)
                self.keep(key, fetched)
            finally:
                self.refreshing.discard(key)

        asyncio.get_running_loop().create_task(refresh())

    async def replay(self, entry: Entry, state: str, send: Send) -> None:
        headers = [
            *entry.headers,
            (b"content-length", str(len(entry.body)).encode()),
            (b"x-cache", state.encode()),
        ]
        await send({"type": "http.response.start", "status": entry.status, "headers": headers})
        await send({"type": "http.response.body", "body": entry.body})
