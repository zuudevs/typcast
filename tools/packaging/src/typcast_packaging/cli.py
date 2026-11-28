"""Command line interface for the packaging tool.

The tool builds the artifacts of the two SDK packages and the assets of the
release:

- The `wheel` command writes the wheel of the Python SDK.
- The `sdist` command writes the source distribution of the Python SDK.
- The `npm` command writes the package of the TypeScript SDK.
- The `checksums` command writes the checksums of the artifacts.
- The `sbom` command writes the bill of materials of the release.

Every command names its files, so the build never reads a file that the
build graph does not declare.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from typcast_packaging.errors import PackagingError
from typcast_packaging.metadata import read_project
from typcast_packaging.npm_package import build_npm_package
from typcast_packaging.python_package import build_sdist, build_wheel
from typcast_packaging.release import write_checksums, write_sbom

# The name of the generator that writes the artifacts. The name appears in
# the metadata of the wheel.
GENERATOR = "typcast-packaging 0.1.0"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="typcast-packaging",
        description="Build the release artifacts of the Typcast packages.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    wheel = commands.add_parser(
        "wheel",
        help="Write the wheel of the Python SDK.",
    )
    _add_package_arguments(wheel)

    sdist = commands.add_parser(
        "sdist",
        help="Write the source distribution of the Python SDK.",
    )
    _add_package_arguments(sdist)

    npm = commands.add_parser(
        "npm",
        help="Write the package of the TypeScript SDK.",
    )
    _add_package_arguments(npm)

    checksums = commands.add_parser(
        "checksums",
        help="Write the checksums of the artifacts of the release.",
    )
    checksums.add_argument(
        "--artifact",
        dest="artifacts",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="One artifact: its name in the release and the path of the file.",
    )
    checksums.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="File that receives the checksums.",
    )

    sbom = commands.add_parser(
        "sbom",
        help="Write the bill of materials of the release.",
    )
    sbom.add_argument(
        "--version",
        required=True,
        help="Version of the release.",
    )
    sbom.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="File that receives the bill of materials.",
    )

    return parser


def _add_package_arguments(parser: argparse.ArgumentParser) -> None:
    """Adds the arguments that every package command needs."""
    parser.add_argument(
        "--manifest",
        "-m",
        type=Path,
        required=True,
        help="Manifest of the package.",
    )
    parser.add_argument(
        "--source",
        dest="sources",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="One file of the package: its path in the package and the path "
        "of the file.",
    )
    parser.add_argument(
        "--license",
        dest="licenses",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="One file of the license: its name in the package and the path "
        "of the file.",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=None,
        help="Readme of the package.",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="Directory that receives the artifact.",
    )


def _pairs(entries: Sequence[str], kind: str) -> list[tuple[str, Path]]:
    """Returns the name and the path of every entry of an argument."""
    values: list[tuple[str, Path]] = []
    for entry in entries:
        name, separator, path = entry.partition("=")
        if not separator or not name or not path:
            raise PackagingError(
                f"invalid {kind} entry {entry!r}; expected NAME=PATH"
            )
        values.append((name, Path(path)))
    return values


def _read_bytes(path: Path, kind: str) -> bytes:
    """Returns the content of a file of the package."""
    if not path.is_file():
        raise PackagingError(f"the {kind} is not found: {path}")
    return path.read_bytes()


def _read_text(path: Path, kind: str) -> str:
    """Returns the text of a file of the package."""
    return _read_bytes(path, kind).decode("utf-8")


def _wheel(args: argparse.Namespace) -> int:
    project = read_project(args.manifest)
    sources = _pairs(args.sources, "source")
    licenses = [
        (name, _read_bytes(path, "license")) for name, path in _pairs(args.licenses, "license")
    ]
    readme = _read_text(args.readme, "readme") if args.readme is not None else None
    name = build_wheel(project, sources, licenses, readme, args.output, GENERATOR)
    print(name)
    return 0


def _sdist(args: argparse.Namespace) -> int:
    project = read_project(args.manifest)
    sources = _pairs(args.sources, "source")
    licenses = [
        (name, _read_bytes(path, "license")) for name, path in _pairs(args.licenses, "license")
    ]
    manifest = _read_bytes(args.manifest, "manifest")
    readme = _read_bytes(args.readme, "readme") if args.readme is not None else None
    name = build_sdist(project, sources, manifest, licenses, readme, args.output)
    print(name)
    return 0


def _npm(args: argparse.Namespace) -> int:
    if not args.manifest.is_file():
        raise PackagingError(f"the manifest is not found: {args.manifest}")
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise PackagingError(
            f"the manifest is not valid JSON: {args.manifest}"
        ) from error
    sources = _pairs(args.sources, "source")
    licenses = [
        (name, _read_bytes(path, "license")) for name, path in _pairs(args.licenses, "license")
    ]
    readme = _read_bytes(args.readme, "readme") if args.readme is not None else None
    name = build_npm_package(manifest, sources, licenses, readme, args.output)
    print(name)
    return 0


def _checksums(args: argparse.Namespace) -> int:
    artifacts = _pairs(args.artifacts, "artifact")
    for _, path in artifacts:
        if not path.is_file():
            raise PackagingError(f"the artifact is not found: {path}")
    write_checksums(artifacts, args.output)
    print(f"wrote {len(artifacts)} checksums to {args.output}")
    return 0


def _sbom(args: argparse.Namespace) -> int:
    identifier = write_sbom(args.version, args.output)
    print(identifier)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        if args.command == "wheel":
            return _wheel(args)
        if args.command == "sdist":
            return _sdist(args)
        if args.command == "npm":
            return _npm(args)
        if args.command == "checksums":
            return _checksums(args)
        return _sbom(args)
    except PackagingError as error:
        print(f"typcast-packaging: error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
