from collections.abc import Callable

OnProgress = Callable[[int, int], None]


def ignore_progress(done: int, total: int) -> None:
    return None
