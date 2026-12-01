"""The builder of the Python package.

The builder writes the wheel and the source distribution of the Python SDK
without a third-party build backend, so that the build needs no network
access and no tool that the repository does not pin. The format of the two
artifacts follows the Python packaging authority:

- The wheel is a zip file that holds the package, the metadata of the
  distribution, the wheel metadata, the license, and the record of the files.
  The license sits in the directory `licenses` of the metadata, and the
  metadata names it with the path relative to that directory.
- The source distribution is a gzip-compressed tarball that holds the
  manifest, the readme, the license, the metadata of the distribution, and the
  sources of the package in the layout of the repository.

The name of the wheel carries the name and the version of the package, so that
an installer recognizes the artifact. The name of the source distribution
carries them as well.
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path
from typing import Any

from typcast_packaging.archive import gzip_tar, zip_stream
from typcast_packaging.errors import PackagingError
from typcast_packaging.metadata import metadata_text, wheel_text

# The tag of the wheel. The package is pure Python and works with every
# version of Python 3.
WHEEL_TAG = "py3-none-any"


def wheel_name(project: dict[str, Any]) -> str:
    """Returns the name of the wheel of the package."""
    return f"{project['name']}-{project['version']}-{WHEEL_TAG}.whl"


def sdist_name(project: dict[str, Any]) -> str:
    """Returns the name of the source distribution of the package."""
    return f"{project['name']}-{project['version']}.tar.gz"


def build_wheel(
    project: dict[str, Any],
    sources: list[tuple[str, Path]],
    licenses: list[tuple[str, bytes]],
    readme: str | None,
    output: Path,
    generator: str,
) -> str:
    """Builds the wheel of the package and returns its name.

    The `sources` are the files of the package and the path that they take in
    the wheel, the `licenses` are the files of the license and their content,
    and the `readme` is the text of the readme of the package.
    """
    name = project["name"]
    version = project["version"]
    dist_info = f"{name}-{version}.dist-info"

    members: list[tuple[str, bytes]] = []
    for relative, path in sources:
        members.append((relative, _read(relative, path)))
    members.append(
        (
            f"{dist_info}/METADATA",
            metadata_text(
                project,
                readme,
                [license_name for license_name, _ in licenses],
            ).encode("utf-8"),
        )
    )
    members.append((f"{dist_info}/WHEEL", wheel_text(generator).encode("utf-8")))
    for license_name, payload in licenses:
        members.append((f"{dist_info}/licenses/{license_name}", payload))

    record_name = f"{dist_info}/RECORD"
    members.append((record_name, record_text(members, record_name)))
    file_name = wheel_name(project)
    _write(output / file_name, zip_stream(members))
    return file_name


def build_sdist(
    project: dict[str, Any],
    sources: list[tuple[str, Path]],
    manifest: bytes,
    licenses: list[tuple[str, bytes]],
    readme: bytes | None,
    output: Path,
) -> str:
    """Builds the source distribution of the package and returns its name.

    The `sources` are the files of the package and the path that they take in
    the distribution, the `manifest` is the content of the manifest of the
    package, the `licenses` are the files of the license and their content,
    and the `readme` is the content of the readme of the package.
    """
    name = project["name"]
    version = project["version"]
    root = f"{name}-{version}"

    description = readme.decode("utf-8") if readme is not None else None
    members: list[tuple[str, bytes]] = [
        (f"{root}/PKG-INFO", metadata_text(project, description).encode("utf-8")),
        (f"{root}/pyproject.toml", manifest),
    ]
    if readme is not None:
        members.append((f"{root}/README.md", readme))
    for license_name, payload in licenses:
        members.append((f"{root}/{license_name}", payload))
    for relative, path in sources:
        members.append((f"{root}/{relative}", _read(relative, path)))

    file_name = sdist_name(project)
    _write(output / file_name, gzip_tar(members))
    return file_name


def record_text(members: list[tuple[str, bytes]], record_name: str) -> bytes:
    """Returns the record of the files of a wheel.

    The record names every file of the wheel with the hash and the size of its
    content. The record itself carries no hash, because a file cannot hold
    its own hash.
    """
    entries: dict[str, str] = {}
    for name, payload in members:
        if name == record_name:
            continue
        digest = base64.urlsafe_b64encode(hashlib.sha256(payload).digest())
        entries[name] = f"sha256={digest.rstrip(b'=').decode('ascii')},{len(payload)}"
    entries[record_name] = ""
    lines = [
        f"{name},{entries[name]}" if entries[name] else f"{name},,"
        for name in sorted(entries)
    ]
    return ("\n".join(lines) + "\n").encode("utf-8")


def _read(relative: str, path: Path) -> bytes:
    """Returns the content of a file of the package."""
    if not path.is_file():
        raise PackagingError(f"the file of the package is missing: {relative}")
    return path.read_bytes()


def _write(path: Path, payload: bytes) -> None:
    """Writes an artifact and creates the directory of its parent."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
