"""The builder of the npm package.

The builder writes the package of the TypeScript SDK without the npm client,
so that the build needs no network access and no tool that the repository
does not pin. The format of the artifact follows the npm registry:

- The artifact is a gzip-compressed tarball whose members sit under the
  directory `package`, which is the directory that npm unpacks.
- The manifest of the package is the manifest of the SDK without the flag
  `private`, because the flag refuses a publication. The builder drops the flag
  in any case, so that the rule holds even when a manifest of an older checkout
  still carries it.
- The name of the artifact carries the name and the version of the package.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from typcast_packaging.archive import gzip_tar
from typcast_packaging.errors import PackagingError

# The directory of the members of the package. The npm client unpacks the
# artifact into this directory.
PACKAGE_PREFIX = "package"


def package_name(manifest: dict[str, Any]) -> str:
    """Returns the name of the artifact of the package."""
    name = manifest.get("name")
    version = manifest.get("version")
    if not isinstance(name, str) or not name:
        raise PackagingError("the manifest holds no name")
    if not isinstance(version, str) or not version:
        raise PackagingError("the manifest holds no version")
    return f"{name}-{version}.tgz"


def published_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """Returns the manifest of the published package.

    The function drops the flag `private`, because the flag refuses a
    publication, and it keeps every other field of the manifest.
    """
    published = {key: value for key, value in manifest.items() if key != "private"}
    return published


def build_npm_package(
    manifest: dict[str, Any],
    sources: list[tuple[str, Path]],
    licenses: list[tuple[str, bytes]],
    readme: bytes | None,
    output: Path,
) -> str:
    """Builds the package of the npm SDK and returns the name of the artifact.

    The `sources` are the files of the package and the path that they take in
    the package, the `licenses` are the files of the license and their
    content, and the `readme` is the content of the readme of the package.
    """
    published = published_manifest(manifest)
    members: list[tuple[str, bytes]] = [
        (
            f"{PACKAGE_PREFIX}/package.json",
            (json.dumps(published, indent=2, ensure_ascii=False) + "\n").encode("utf-8"),
        )
    ]
    if readme is not None:
        members.append((f"{PACKAGE_PREFIX}/README.md", readme))
    for license_name, payload in licenses:
        members.append((f"{PACKAGE_PREFIX}/{license_name}", payload))
    for relative, path in sources:
        if not path.is_file():
            raise PackagingError(f"the file of the package is missing: {relative}")
        members.append((f"{PACKAGE_PREFIX}/{relative}", path.read_bytes()))

    file_name = package_name(manifest)
    output.mkdir(parents=True, exist_ok=True)
    (output / file_name).write_bytes(gzip_tar(members))
    return file_name
