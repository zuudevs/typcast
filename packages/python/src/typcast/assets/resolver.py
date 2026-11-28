"""The resolution of the assets of a document.

The layer finds the files that a document references, checks them against the
rules of `docs/specifications/assets.md`, and copies them into a workspace
that mirrors their relative paths. The TypeScript SDK applies the same rules
in `src/assets/resolver.ts`, so that both SDKs resolve the same document the
same way.
"""

from __future__ import annotations

import errno
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator, NoReturn

from typcast.api import require_api_instance
from typcast.assets.config import AssetConfig
from typcast.assets.paths import normalize_asset_path
from typcast.diagnostics import (
    CODE_ASSET_NOT_FOUND,
    CODE_ASSET_SPECIAL_FILE,
    CODE_ASSET_TRAVERSAL,
    CODE_ASSET_UNREADABLE,
    CODE_INVALID_ASSET_ROOT,
    CODE_INVALID_ARGUMENT,
    CODE_OUTPUT_NOT_WRITTEN,
    raise_api,
    raise_config,
    raise_io,
    safe_value,
)
from typcast.models.blocks import Image
from typcast.models.document import Document

__all__ = [
    "MAX_IMAGE_BYTES",
    "MAX_MODULE_BYTES",
    "MAX_TOTAL_ASSET_BYTES",
    "AssetPlan",
    "ResolvedAsset",
    "StagedAsset",
    "resolve_assets",
    "stage_assets",
]

# The maximum number of bytes of one image.
MAX_IMAGE_BYTES = 52_428_800

# The maximum number of bytes of one module.
MAX_MODULE_BYTES = 10_485_760

# The maximum number of bytes of all the assets of one document.
MAX_TOTAL_ASSET_BYTES = 524_288_000

# The kind of an asset that an image names.
KIND_IMAGE = "image"

# The kind of an asset that a module names.
KIND_MODULE = "module"


@dataclass(frozen=True)
class ResolvedAsset:
    """One file of the asset root that a document references."""

    # The normalized relative path of the file, such as `figures/revenue.png`.
    path: str

    # The absolute real path of the file.
    source: Path

    # The number of bytes of the file.
    size: int

    # The kind of the reference: `image` or `module`.
    kind: str


@dataclass(frozen=True)
class AssetPlan:
    """The files of the asset root that a document references."""

    # The absolute real path of the asset root.
    root: Path

    # The resolved files, in the order of the document.
    assets: tuple[ResolvedAsset, ...]


@dataclass(frozen=True)
class StagedAsset:
    """One file that the layer copied into a workspace."""

    # The normalized relative path of the file.
    path: str

    # The number of bytes of the file.
    size: int


@dataclass(frozen=True)
class _Reference:
    """One path that a document names."""

    # The path as the document holds it.
    value: str

    # The JSON Pointer of the node that holds the path.
    path: str

    # The kind of the reference: `image` or `module`.
    kind: str


def resolve_assets(document: Document, config: AssetConfig) -> AssetPlan:
    """Returns the files that a document references.

    The function resolves every image and every module of the document
    against the asset root of the configuration. A path that breaks a rule of
    `docs/specifications/assets.md` raises an error, and the function returns
    no partial plan.
    """
    require_api_instance(document, Document, "/document", "Document")
    require_api_instance(config, AssetConfig, "/config", "AssetConfig")
    root = _resolve_root(config.asset_root)
    assets: list[ResolvedAsset] = []
    sources: dict[str, Path] = {}
    for reference in _references(document):
        normalized = normalize_asset_path(reference.value, reference.path)
        resolved = _resolve_file(root, normalized, reference)
        previous = sources.get(normalized)
        if previous is not None:
            if previous != resolved.source:
                raise_io(
                    CODE_ASSET_UNREADABLE,
                    f"'{reference.path}' names the file '{normalized}', which "
                    "another file of the document already names.",
                    reference.path,
                    {"path": normalized, "reason": "conflict"},
                )
            # A path that two nodes name is copied once.
            continue
        sources[normalized] = resolved.source
        assets.append(resolved)
    return AssetPlan(root=root, assets=tuple(assets))


def stage_assets(
    plan: AssetPlan,
    destination: Path | str,
) -> tuple[StagedAsset, ...]:
    """Copies the files of a plan into a workspace.

    The function mirrors the relative paths of the files in the workspace, so
    that the emitted source names them the same way. The workspace is created
    when it does not exist, and the function returns the files that it copied.
    """
    require_api_instance(plan, AssetPlan, "/plan", "AssetPlan")
    target = _checked_destination(destination)
    _make_directory(target)
    total = 0
    staged: list[StagedAsset] = []
    sources: dict[str, Path] = {}
    for asset in plan.assets:
        previous = sources.get(asset.path)
        if previous is not None:
            if previous != asset.source:
                raise_io(
                    CODE_ASSET_UNREADABLE,
                    f"'{asset.path}' is the destination of two different files.",
                    None,
                    {"path": asset.path, "reason": "conflict"},
                )
            # A path that two files of the plan name is copied once.
            continue
        total += asset.size
        if total > MAX_TOTAL_ASSET_BYTES:
            raise_io(
                CODE_ASSET_UNREADABLE,
                f"the assets of the document must not hold more than "
                f"{MAX_TOTAL_ASSET_BYTES} bytes, got {total}.",
                None,
                {"limit": MAX_TOTAL_ASSET_BYTES, "bytes": total},
            )
        sources[asset.path] = asset.source
        destination_path = target / asset.path
        _make_directory(destination_path.parent)
        try:
            shutil.copyfile(asset.source, destination_path)
        except OSError as error:
            raise_io(
                CODE_OUTPUT_NOT_WRITTEN,
                f"'{asset.path}' could not be written: {_reason(error)}.",
                None,
                {"path": asset.path},
            )
        staged.append(StagedAsset(path=asset.path, size=asset.size))
    return tuple(staged)


def _references(document: Document) -> Iterator[_Reference]:
    """Returns the paths that a document names.

    The blocks come before the modules, because the IR holds the blocks first.
    The order is the order of the validation engine, so that both SDKs report
    the same problem of the same document.
    """
    for index, block in enumerate(document.contents):
        if isinstance(block, Image):
            yield _Reference(block.path, f"/contents/{index}/path", KIND_IMAGE)
    for index, module in enumerate(document.modules):
        yield _Reference(module.path, f"/modules/{index}/path", KIND_MODULE)


def _resolve_root(value: Path) -> Path:
    """Returns the absolute real path of the asset root.

    The root must be an existing directory that the process can read. A root
    that is missing or that is not a directory is a configuration error, and
    it is reported before the layer reads a file of it.
    """
    candidate = value if value.is_absolute() else Path.cwd() / value
    try:
        real = Path(os.path.realpath(candidate, strict=True))
    except OSError:
        _raise_invalid_root(value, "missing")
    if not real.is_dir():
        _raise_invalid_root(value, "not_a_directory")
    if not os.access(real, os.R_OK):
        _raise_invalid_root(value, "unreadable")
    return real


def _resolve_file(root: Path, normalized: str, reference: _Reference) -> ResolvedAsset:
    """Returns the file that a path of the document names.

    The file must exist, it must be a regular file, it must be readable, and
    its real path must stay inside the asset root.
    """
    candidate = root / normalized
    try:
        real = Path(os.path.realpath(candidate, strict=True))
    except OSError as error:
        if error.errno == errno.ENOENT:
            raise_io(
                CODE_ASSET_NOT_FOUND,
                f"'{reference.path}' names the file '{normalized}', which does "
                "not exist.",
                reference.path,
                {"path": normalized},
            )
        raise_io(
            CODE_ASSET_UNREADABLE,
            f"'{reference.path}' names the file '{normalized}', which could "
            f"not be resolved: {_reason(error)}.",
            reference.path,
            {"path": normalized},
        )
    if not _is_inside(root, real):
        raise_io(
            CODE_ASSET_TRAVERSAL,
            f"'{reference.path}' names the file '{normalized}', which is "
            "outside the asset root.",
            reference.path,
            {"path": normalized, "reason": "outside_root"},
        )
    try:
        status = os.stat(real)
    except OSError as error:
        raise_io(
            CODE_ASSET_UNREADABLE,
            f"'{reference.path}' names the file '{normalized}', which could "
            f"not be read: {_reason(error)}.",
            reference.path,
            {"path": normalized},
        )
    if not os.path.isfile(real):
        raise_io(
            CODE_ASSET_SPECIAL_FILE,
            f"'{reference.path}' names the file '{normalized}', which is not "
            "a regular file.",
            reference.path,
            {"path": normalized},
        )
    size = status.st_size
    limit = MAX_IMAGE_BYTES if reference.kind == KIND_IMAGE else MAX_MODULE_BYTES
    if size > limit:
        raise_io(
            CODE_ASSET_UNREADABLE,
            f"'{reference.path}' names the file '{normalized}', which holds "
            f"more than {limit} bytes.",
            reference.path,
            {"limit": limit, "bytes": size, "path": normalized},
        )
    try:
        with open(real, "rb") as handle:
            handle.read(1)
    except OSError as error:
        raise_io(
            CODE_ASSET_UNREADABLE,
            f"'{reference.path}' names the file '{normalized}', which could "
            f"not be read: {_reason(error)}.",
            reference.path,
            {"path": normalized},
        )
    return ResolvedAsset(
        path=normalized,
        source=real,
        size=size,
        kind=reference.kind,
    )


def _is_inside(root: Path, candidate: Path) -> bool:
    """Returns whether a real path stays inside the real asset root.

    The comparison follows the case rules of the host file system, because the
    SDK does not make the paths of Windows case-sensitive.
    """
    root_text = os.path.normcase(str(root))
    candidate_text = os.path.normcase(str(candidate))
    if candidate_text == root_text:
        return True
    return candidate_text.startswith(root_text + os.sep)


def _checked_destination(value: Any) -> Path:
    """Returns the destination of the workspace after checking its type."""
    if isinstance(value, str):
        if value == "":
            _raise_invalid_destination(value)
        return Path(value)
    if isinstance(value, os.PathLike):
        return Path(os.fspath(value))
    _raise_invalid_destination(value)


def _raise_invalid_destination(value: Any) -> NoReturn:
    """Raises the diagnostic of a destination of an unexpected type."""
    raise_api(
        CODE_INVALID_ARGUMENT,
        "'/destination' must be a path.",
        "/destination",
        {"expected": "a path", "value": safe_value(value)},
    )


def _make_directory(path: Path) -> None:
    """Creates a directory of the workspace."""
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise_io(
            CODE_OUTPUT_NOT_WRITTEN,
            f"'{path}' could not be created: {_reason(error)}.",
            None,
            {"path": str(path)},
        )


def _raise_invalid_root(value: Path, reason: str) -> NoReturn:
    """Raises the diagnostic of an asset root that the layer cannot use."""
    rules = {
        "missing": "does not exist",
        "not_a_directory": "is not a directory",
        "unreadable": "is not readable",
    }
    raise_config(
        CODE_INVALID_ASSET_ROOT,
        f"'/asset_root' {rules[reason]}.",
        "/asset_root",
        {"reason": reason, "value": safe_value(str(value))},
    )


def _reason(error: OSError) -> str:
    """Returns the reason of a failure of the file system.

    The message of the error of the host holds the text of the platform, so
    the layer reports the name of the error instead, and both SDKs report the
    same reason for the same failure.
    """
    names = {
        errno.ENOENT: "the file does not exist",
        errno.EACCES: "the file cannot be read",
        errno.EPERM: "the file cannot be read",
        errno.ELOOP: "the file holds a symbolic link loop",
        errno.ENOTDIR: "a segment of the path is not a directory",
        errno.EISDIR: "the path is a directory",
        errno.ENAMETOOLONG: "the path is too long",
        errno.EXDEV: "the file is on another device",
    }
    code = error.errno
    if code in names:
        return names[code]
    return "the file system refused the operation"
