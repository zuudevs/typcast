"""The temporary workspace of one compilation.

The adapter creates a unique directory for every compilation. The directory
holds the emitted source, the copied assets, the local packages, the package
cache, and the output of the compiler. The adapter removes the directory
after the compilation, whatever the result of the compilation is. The
TypeScript SDK applies the same rules in `src/compiler/workspace.ts`.
"""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "DOCUMENT_NAME",
    "OUTPUT_NAME",
    "PACKAGES_DIRECTORY",
    "PACKAGE_CACHE_DIRECTORY",
    "Workspace",
    "create_workspace",
    "remove_workspace",
    "write_source",
]

# The name of the emitted source in the workspace.
DOCUMENT_NAME = "document.typ"

# The name of the output of the compiler in the workspace.
OUTPUT_NAME = "output.pdf"

# The directory of the local packages in the workspace. Typst looks for a
# local package in this directory, because the root of the workspace is the
# root of the compilation.
PACKAGES_DIRECTORY = "packages"

# The directory of the package cache in the workspace. The adapter points the
# cache of the compiler at it, so that every package artifact stays inside
# the workspace and is removed with it.
PACKAGE_CACHE_DIRECTORY = "package-cache"


@dataclass(frozen=True)
class Workspace:
    """The directory of one compilation."""

    # The directory of the workspace.
    root: Path

    # The path of the emitted source.
    document: Path

    # The path of the output of the compiler.
    output: Path

    # The directory of the local packages.
    packages: Path

    # The directory of the package cache.
    package_cache: Path


def create_workspace() -> Workspace:
    """Creates the workspace of one compilation.

    The function creates a unique directory in the temporary directory of the
    host, and it creates the directories of the local packages and of the
    package cache.
    """
    root = Path(tempfile.mkdtemp(prefix="typcast-"))
    packages = root / PACKAGES_DIRECTORY
    package_cache = root / PACKAGE_CACHE_DIRECTORY
    packages.mkdir()
    package_cache.mkdir()
    return Workspace(
        root=root,
        document=root / DOCUMENT_NAME,
        output=root / OUTPUT_NAME,
        packages=packages,
        package_cache=package_cache,
    )


def remove_workspace(workspace: Workspace) -> None:
    """Removes the workspace of one compilation."""
    shutil.rmtree(workspace.root, ignore_errors=True)


def write_source(workspace: Workspace, source: str) -> None:
    """Writes the emitted source into the workspace.

    The source is UTF-8 without a byte order mark, and it holds the line
    endings of LF, so that the compiler reads the same bytes on every
    platform.
    """
    workspace.document.write_text(source, encoding="utf-8", newline="\n")
