"""The configuration of the compiler adapter.

The configuration names the compiler, the asset root, the timeout of the
compilation, and the flag that allows an unsupported Typst version. Every
value is passed per call and is never stored in the document. The TypeScript
SDK applies the same rules in `src/compiler/config.ts`.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from typcast.diagnostics import (
    CODE_INVALID_ARGUMENT,
    CODE_INVALID_TIMEOUT,
    raise_api,
    raise_config,
    safe_text,
    safe_value,
)

__all__ = [
    "DEFAULT_TIMEOUT_SECONDS",
    "CompileConfig",
]

# The default timeout of one compilation, in seconds.
DEFAULT_TIMEOUT_SECONDS = 60.0


@dataclass(frozen=True)
class CompileConfig:
    """The configuration of the compiler adapter.

    The `typst_path` names the compiler. The path is empty when the adapter
    looks for the compiler on the `PATH` of the process. The `asset_root` is
    the directory that holds the images and the modules of the document, and
    it is required only when the document names an image or a module.
    """

    typst_path: Path | str | None = None
    asset_root: Path | str | None = None
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    allow_unsupported_typst: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "typst_path",
            _checked_path(self.typst_path, "/typst_path"),
        )
        object.__setattr__(
            self,
            "asset_root",
            _checked_path(self.asset_root, "/asset_root"),
        )
        object.__setattr__(
            self,
            "timeout_seconds",
            _checked_timeout(self.timeout_seconds),
        )
        object.__setattr__(
            self,
            "allow_unsupported_typst",
            _checked_flag(self.allow_unsupported_typst),
        )


def _checked_path(value: Any, path: str) -> Path | None:
    """Returns a path of the configuration after checking its type.

    A path is a string or a path-like object. A value of another type is a
    misuse of the public API, and it is reported before the adapter reads the
    file system. The TypeScript SDK accepts a string only, because the
    language holds no path type.
    """
    if value is None:
        return None
    if isinstance(value, str):
        if value == "":
            _raise_invalid_path(path, value)
        return Path(value)
    if isinstance(value, os.PathLike):
        return Path(os.fspath(value))
    _raise_invalid_path(path, value)


def _raise_invalid_path(path: str, value: Any) -> None:
    """Raises the diagnostic of a path of an unexpected type."""
    raise_api(
        CODE_INVALID_ARGUMENT,
        f"'{path}' must be a path.",
        path,
        {"expected": "a path", "value": safe_value(value)},
    )


def _checked_timeout(value: Any) -> float:
    """Returns the timeout of the compilation after checking its value.

    The timeout is a number of seconds, so it must be a number that is finite
    and that is positive. The TypeScript SDK applies the same rule, so that
    both SDKs reject the same value with the same diagnostic.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise_api(
            CODE_INVALID_ARGUMENT,
            "'/timeout_seconds' must be a number.",
            "/timeout_seconds",
            {"expected": "a number"},
        )
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise_config(
            CODE_INVALID_TIMEOUT,
            f"'/timeout_seconds' must be a positive finite number, got "
            f"'{safe_text(value)}'.",
            "/timeout_seconds",
            {"value": safe_value(value)},
        )
    return number


def _checked_flag(value: Any) -> bool:
    """Returns the flag of the unsupported version after checking its type."""
    if not isinstance(value, bool):
        raise_api(
            CODE_INVALID_ARGUMENT,
            "'/allow_unsupported_typst' must be a boolean.",
            "/allow_unsupported_typst",
            {"expected": "a boolean"},
        )
    return value
