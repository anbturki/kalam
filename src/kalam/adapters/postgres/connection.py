import functools
import time
from collections.abc import Callable

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import DBAPIError

RECYCLE_SECONDS = 240
WARM_CONNECTIONS = 3
POOL_SIZE = 10
POOL_OVERFLOW = 20
POOL_WAIT_SECONDS = 30
RETRY_ATTEMPTS = 4
RETRY_BACKOFF_SECONDS = 0.5
# libpq keepalive/timeout params: without them a connection Neon drops silently blocks a read for hours.
LIBPQ_TIMEOUTS = {
    "connect_timeout": 10,
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 3,
    "tcp_user_timeout": 60_000,
}


@functools.cache
def connect(url: str) -> Engine:
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=RECYCLE_SECONDS,
        pool_size=POOL_SIZE,
        max_overflow=POOL_OVERFLOW,
        pool_timeout=POOL_WAIT_SECONDS,
        connect_args=LIBPQ_TIMEOUTS,
    )


def keep_warm(url: str, connections: int = WARM_CONNECTIONS) -> None:
    engine = connect(url)
    held = [engine.connect() for _ in range(connections)]
    for connection in held:
        connection.execute(text("select 1"))
        connection.close()


def retry_dropped[**P, R](call: Callable[P, R]) -> Callable[P, R]:
    """Neon closes idle or restarting connections; the next attempt gets a fresh one."""

    @functools.wraps(call)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        for attempt in range(RETRY_ATTEMPTS):
            try:
                return call(*args, **kwargs)
            except DBAPIError as error:
                if not error.connection_invalidated and "SSL" not in str(error.orig):
                    raise
                if attempt == RETRY_ATTEMPTS - 1:
                    raise
                time.sleep(RETRY_BACKOFF_SECONDS * (attempt + 1))
        raise AssertionError("unreachable")

    return wrapper
