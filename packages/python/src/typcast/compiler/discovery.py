"""The discovery of the Typst compiler and the rule of its version.

The adapter resolves the compiler in the order of the compiler
specification: the explicit path of the configuration first, and the `typst`
executable of the `PATH` of the process second. The adapter never searches
arbitrary directories, never installs the compiler, and never invokes a
shell. The TypeScript SDK applies the same rules in
`src/compiler/discovery.ts`.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from typcast.diagnostics import (
    CODE_COMPILER_NOT_FOUND,
    CODE_INVALID_COMPILER_PATH,
    raise_compiler,
    raise_config,
    safe_value,
)

__all__ = [
    "COMPILER_NAME",
    "MAXIMUM_TYPST_VERSION",
    "MINIMUM_TYPST_VERSION",
    "SUPPORTED_TYPST_RANGE",
    "VERSION_TIMEOUT_SECONDS",
    "find_compiler",
    "parse_version",
    "version_is_supported",
]

# The name of the compiler on the `PATH` of the process.
COMPILER_NAME = "typst"

# The oldest supported version of the compiler.
MINIMUM_TYPST_VERSION = (0, 15, 0)

# The first version that the supported range does not hold. The range is one
# minor line, so a new minor release needs a compatibility review.
MAXIMUM_TYPST_VERSION = (0, 16, 0)

# The supported range, as it is shown in the messages of the diagnostics.
SUPPORTED_TYPST_RANGE = ">=0.15.0 <0.16.0"

# The timeout of the version query, in seconds.
VERSION_TIMEOUT_SECONDS = 10.0

# The pattern of a semantic version in the output of the version query.
_VERSION_PATTERN = re.compile(r"(\d+)\.(\d+)\.(\d+)")

# The extensions that Windows uses to find an executable. The adapter reads
# the `PATHEXT` of the process and falls back to the list of the platform.
_DEFAULT_PATHEXT = ".COM;.EXE;.BAT;.CMD"


def find_compiler(typst_path: Path | None) -> Path:
    """Returns the compiler that the adapter invokes.

    The explicit path of the configuration wins over the `PATH` of the
    process. A path that names no executable file is reported, and the
    adapter never searches another directory for it.
    """
    if typst_path is not None:
        return _explicit_compiler(typst_path)
    return _compiler_on_path()


def parse_version(output: str) -> tuple[int, int, int] | None:
    """Returns the first semantic version of the output of the version query.

    The function returns `None` when the output holds no version, and the
    adapter reports the failure with `TYPCAST-COMPILER-0006`.
    """
    match = _VERSION_PATTERN.search(output)
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


def version_is_supported(version: tuple[int, int, int]) -> bool:
    """Returns whether a version is inside the supported range."""
    return MINIMUM_TYPST_VERSION <= version < MAXIMUM_TYPST_VERSION


def _explicit_compiler(typst_path: Path) -> Path:
    """Returns the compiler of the explicit path of the configuration."""
    candidate = typst_path if typst_path.is_absolute() else Path.cwd() / typst_path
    for name in _candidate_names(candidate):
        if not name.exists():
            continue
        if not name.is_file():
            raise_config(
                CODE_INVALID_COMPILER_PATH,
                f"'/typst_path' names '{typst_path}', which is not an "
                "executable file.",
                "/typst_path",
                {"reason": "not_a_file", "value": safe_value(str(typst_path))},
            )
        if not _is_executable(name):
            raise_config(
                CODE_INVALID_COMPILER_PATH,
                f"'/typst_path' names '{typst_path}', which is not an "
                "executable file.",
                "/typst_path",
                {"reason": "not_executable", "value": safe_value(str(typst_path))},
            )
        return name
    raise_compiler(
        CODE_COMPILER_NOT_FOUND,
        f"'/typst_path' names '{typst_path}', which does not exist.",
        None,
        {"path": str(typst_path)},
    )


def _compiler_on_path() -> Path:
    """Returns the compiler of the `PATH` of the process."""
    for directory in _path_directories():
        for name in _candidate_names(directory / COMPILER_NAME):
            if name.is_file() and _is_executable(name):
                return name
    raise_compiler(
        CODE_COMPILER_NOT_FOUND,
        f"'{COMPILER_NAME}' was not found on the PATH.",
        None,
        {"command": COMPILER_NAME},
    )


def _path_directories() -> list[Path]:
    """Returns the directories of the `PATH` of the process."""
    value = os.environ.get("PATH", "")
    directories = []
    for entry in value.split(os.pathsep):
        if entry:
            directories.append(Path(entry))
    return directories


def _candidate_names(candidate: Path) -> list[Path]:
    """Returns the names that a path of the compiler can have.

    Windows finds an executable through the extensions of the `PATHEXT` of
    the process, so a path without an extension names the file of every
    extension. The other platforms use the path as it is.
    """
    if os.name != "nt" or candidate.suffix:
        return [candidate]
    names = [candidate]
    for extension in _pathext():
        names.append(candidate.with_name(candidate.name + extension))
    return names


def _pathext() -> list[str]:
    """Returns the extensions that Windows uses to find an executable."""
    value = os.environ.get("PATHEXT", _DEFAULT_PATHEXT)
    extensions = []
    for entry in value.split(";"):
        entry = entry.strip()
        if entry:
            extensions.append(entry)
    return extensions


def _is_executable(path: Path) -> bool:
    """Returns whether a file can be executed by the process.

    Windows decides with the extension of the file, so every file is an
    executable there. The other platforms use the permission of the file.
    """
    if os.name == "nt":
        return True
    return os.access(path, os.X_OK)
