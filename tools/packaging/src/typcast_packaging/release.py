"""The release assets of the GitHub Release.

The release carries the checksum of every artifact and a bill of materials, so
that a consumer can verify what it installed and what the artifact contains.

The checksum file follows the format of the `sha256sum` tool: the hash, two
spaces, and the name of the file. The bill of materials follows the
CycloneDX 1.6 format in JSON. The two packages have no runtime dependency, so
the bill of materials names the two packages and no other component.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

# The format of the bill of materials.
BOM_FORMAT = "CycloneDX"

# The version of the format of the bill of materials.
SPEC_VERSION = "1.6"

# The namespace of the identifier of the bill of materials. The identifier is
# derived from the name and the version of the release, so that two builds of
# the same release carry the same identifier.
UUID_NAMESPACE = uuid.UUID("6ba7b811-9dad-11d1-80b4-00c04fd430c8")

# The license of the packages.
LICENSE_ID = "Apache-2.0"


def write_checksums(artifacts: list[tuple[str, Path]], output: Path) -> list[str]:
    """Writes the checksums of the artifacts and returns their names.

    The `artifacts` are the name of every artifact and the file that holds
    it. The names are sorted, so that the file is the same on every platform.
    """
    lines = []
    for name, path in sorted(artifacts):
        lines.append(f"{sha256(path)}  {name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return [name for name, _ in artifacts]


def sha256(path: Path) -> str:
    """Returns the hash of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def write_sbom(version: str, output: Path) -> str:
    """Writes the bill of materials of the release and returns its identifier.

    The identifier is derived from the name and the version of the release, so
    that two builds of the same release carry the same bill of materials.
    """
    document = sbom_document(version)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(document, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return str(document["serialNumber"])


def sbom_document(version: str) -> dict[str, Any]:
    """Returns the bill of materials of the release.

    The two packages have no runtime dependency, so the bill of materials
    names them and no other component.
    """
    identifier = uuid.uuid5(UUID_NAMESPACE, f"typcast@{version}")
    return {
        "bomFormat": BOM_FORMAT,
        "specVersion": SPEC_VERSION,
        "version": 1,
        "serialNumber": f"urn:uuid:{identifier}",
        "metadata": {
            "component": {
                "type": "application",
                "name": "typcast",
                "version": version,
            }
        },
        "components": [
            {
                "type": "library",
                "name": "typcast",
                "version": version,
                "purl": f"pkg:pypi/typcast@{version}",
                "licenses": [{"license": {"id": LICENSE_ID}}],
            },
            {
                "type": "library",
                "name": "typcast",
                "version": version,
                "purl": f"pkg:npm/typcast@{version}",
                "licenses": [{"license": {"id": LICENSE_ID}}],
            },
        ],
    }
