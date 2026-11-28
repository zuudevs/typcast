"""The invocation of the compiler.

The adapter invokes the compiler without a shell, passes the arguments as an
array, sets the working directory of the process, and captures the standard
output and the standard error separately. The TypeScript SDK applies the same
rules in `src/compiler/process.ts`.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

__all__ = [
    "ProcessResult",
    "run_process",
]


@dataclass(frozen=True)
class ProcessResult:
    """The result of one invocation of the compiler."""

    # The exit code of the process, or `None` when the process was killed or
    # could not be started.
    exit_code: int | None

    # The standard output of the process.
    stdout: str

    # The standard error of the process.
    stderr: str

    # Whether the process was killed because it ran out of time.
    timed_out: bool

    # The reason of a failure to start the process, or `None`.
    error: str | None = None


def run_process(
    executable: Path,
    arguments: Sequence[str],
    cwd: Path,
    timeout_seconds: float,
) -> ProcessResult:
    """Runs the compiler and returns its result.

    The function never waits for the process longer than the timeout. A
    process that runs out of time is killed, and the function returns without
    waiting for the output of the process, because a child of the compiler
    can hold the output open after the compiler itself is gone.
    """
    command = [str(executable), *arguments]
    try:
        process = subprocess.Popen(
            command,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
        )
    except OSError:
        return ProcessResult(
            exit_code=None,
            stdout="",
            stderr="",
            timed_out=False,
            error="the process could not be started",
        )
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired as expired:
        _terminate(process)
        return ProcessResult(
            exit_code=None,
            stdout=_text(expired.stdout),
            stderr=_text(expired.stderr),
            timed_out=True,
        )
    return ProcessResult(
        exit_code=process.returncode,
        stdout=stdout,
        stderr=stderr,
        timed_out=False,
    )


def _terminate(process: subprocess.Popen[str]) -> None:
    """Kills a process that ran out of time and releases its output."""
    try:
        process.kill()
    except OSError:
        pass
    try:
        process.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        pass
    for stream in (process.stdout, process.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass


def _text(value: Any) -> str:
    """Returns the output of a process as text."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value
