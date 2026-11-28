"""The configuration of the asset layer.

The configuration names the directory that holds the assets of a document. The
root is explicit, because the SDK never infers it from the working directory
and never reads it from the document. The TypeScript SDK applies the same rule
in `src/assets/config.ts`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from typcast.diagnostics import CODE_INVALID_ARGUMENT, raise_api, safe_value

__all__ = [
    "AssetConfig",
]


@dataclass(frozen=True)
class AssetConfig:
    """The configuration of the asset layer.

    The `asset_root` is the directory that holds the images and the modules of
    a document. The path may be relative to the working directory, and the
    asset layer resolves it to an absolute real path before it uses it.
    """

    asset_root: Path | str

    def __post_init__(self) -> None:
        object.__setattr__(self, "asset_root", _checked_root(self.asset_root))


def _checked_root(value: Any) -> Path:
    """Returns the asset root after checking the type of the value.

    A path is a string or a path-like object. A value of another type is a
    misuse of the public API, and it is reported before the layer reads the
    file system. The TypeScript SDK accepts a string only, because the
    language holds no path type.
    """
    if isinstance(value, str):
        if value == "":
            _raise_invalid_root(value)
        return Path(value)
    if isinstance(value, os.PathLike):
        return Path(os.fspath(value))
    _raise_invalid_root(value)


def _raise_invalid_root(value: Any) -> None:
    """Raises the diagnostic of an asset root of an unexpected type."""
    raise_api(
        CODE_INVALID_ARGUMENT,
        "'/asset_root' must be a path.",
        "/asset_root",
        {"expected": "a path", "value": safe_value(value)},
    )
