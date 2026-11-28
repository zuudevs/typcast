"""The path rules of the asset layer.

The rules are the ones of `docs/specifications/assets.md`. They are pure
functions of a path string, so that the same path is accepted or rejected the
same way on every platform. The TypeScript SDK applies the same rules in
`src/assets/paths.ts`.
"""

from __future__ import annotations

import re

from typcast.diagnostics import (
    CODE_ASSET_TRAVERSAL,
    CODE_ASSET_UNREADABLE,
    CODE_ASSET_UNSAFE_PATH,
    raise_io,
    safe_value,
)

__all__ = [
    "MAX_ASSET_PATH_LENGTH",
    "normalize_asset_path",
]

# The maximum number of characters of an asset path.
MAX_ASSET_PATH_LENGTH = 1024

# The pattern of a drive letter of Windows. A path that starts with one names
# a file of the host, not a file of the asset root.
_DRIVE_PATTERN = re.compile(r"[A-Za-z]:")

# The pattern of a URI scheme. A path that starts with one names a remote
# resource, and the MVP supports no remote asset.
_SCHEME_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9+.\-]*:")


def normalize_asset_path(value: str, path: str) -> str:
    """Returns the path of an asset in the normalized form of the layer.

    The function replaces the separator of Windows with the separator of the
    document IR, so that the same document names the same asset on every
    platform, and it checks the rules of the path. A path that breaks a rule
    raises an IO error that names the node of the document.

    The `path` is the JSON Pointer of the node that holds the value, such as
    `/contents/0/path`.
    """
    if len(value) > MAX_ASSET_PATH_LENGTH:
        raise_io(
            CODE_ASSET_UNREADABLE,
            f"'{path}' must not hold more than {MAX_ASSET_PATH_LENGTH} "
            f"characters, got {len(value)}.",
            path,
            {"limit": MAX_ASSET_PATH_LENGTH, "length": len(value)},
        )
    for character in value:
        if ord(character) < 0x20 or ord(character) == 0x7F:
            raise_io(
                CODE_ASSET_UNSAFE_PATH,
                f"'{path}' must not hold a control character.",
                path,
                {"reason": "control", "value": safe_value(value)},
            )
    normalized = value.replace("\\", "/")
    if _DRIVE_PATTERN.match(normalized) is not None:
        _raise_unsafe(path, value, "absolute")
    if normalized.startswith("/"):
        _raise_unsafe(path, value, "absolute")
    if _SCHEME_PATTERN.match(normalized) is not None:
        _raise_unsafe(path, value, "uri")
    for segment in normalized.split("/"):
        if segment == "":
            _raise_unsafe(path, value, "empty_segment")
        if segment == ".":
            _raise_unsafe(path, value, "dot_segment")
        if segment == "..":
            raise_io(
                CODE_ASSET_TRAVERSAL,
                f"'{path}' must not hold a '..' segment.",
                path,
                {"reason": "traversal", "value": safe_value(value)},
            )
    return normalized


def _raise_unsafe(path: str, value: str, reason: str) -> None:
    """Raises the diagnostic of a path that is not a safe relative path."""
    rules = {
        "absolute": "must be a relative path, got an absolute path",
        "uri": "must be a relative path, got a URI",
        "empty_segment": "must not hold an empty segment",
        "dot_segment": "must not hold a '.' segment",
    }
    raise_io(
        CODE_ASSET_UNSAFE_PATH,
        f"'{path}' {rules[reason]}.",
        path,
        {"reason": reason, "value": safe_value(value)},
    )
