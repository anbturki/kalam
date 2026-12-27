import base64
import binascii
import hmac

from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse
from starlette.types import ASGIApp, Receive, Scope, Send

HEALTH_PATH = "/health"
CHALLENGE = 'Basic realm="kalam", charset="UTF-8"'


def presented_password(authorization: str) -> str | None:
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "bearer":
        return value.strip()
    if scheme.lower() != "basic":
        return None
    try:
        return base64.b64decode(value, validate=True).decode().partition(":")[2]
    except (binascii.Error, UnicodeDecodeError):
        return None


class AccessPasswordMiddleware:
    """Asks for one shared password: Basic for browsers (any user name), Bearer for programs."""

    def __init__(self, app: ASGIApp, password: str) -> None:
        self.app = app
        self.password = password.encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan" or scope.get("path") == HEALTH_PATH:
            await self.app(scope, receive, send)
            return
        given = presented_password(Headers(scope=scope).get("authorization", ""))
        if given is None or not hmac.compare_digest(given.encode(), self.password):
            refusal = PlainTextResponse(
                "password required", status_code=401, headers={"WWW-Authenticate": CHALLENGE}
            )
            await refusal(scope, receive, send)
            return
        await self.app(scope, receive, send)
