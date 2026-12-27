import os
import signal
import subprocess
import threading
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Finished:
    returncode: int
    stdout: str
    stderr: str


class ToolTimeoutError(RuntimeError):
    pass


def stop_group(process: "subprocess.Popen[str]") -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def run_tool(command: list[str], seconds: float, on_line: Callable[[str], None] | None = None) -> Finished:
    """Runs a tool in its own process group, so a tool that starts others is stopped with all of them.
    With on_line, stderr joins stdout and each line is handed over instead of kept."""
    timed_out = threading.Event()
    with subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT if on_line else subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
    ) as process:

        def give_up() -> None:
            timed_out.set()
            stop_group(process)

        timer = threading.Timer(seconds, give_up)
        timer.start()
        try:
            for line in process.stdout if on_line and process.stdout else ():
                on_line(line)
            stdout, stderr = process.communicate()
        except BaseException:
            stop_group(process)
            raise
        finally:
            timer.cancel()
    if timed_out.is_set():
        raise ToolTimeoutError(
            f"{os.path.basename(command[0])} took longer than {round(seconds / 60)} minutes"
        )
    return Finished(process.returncode, stdout or "", stderr or "")
