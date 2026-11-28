"""A fake Typst compiler for the tests of the compiler adapter.

The fake mimics the parts of the Typst CLI that the adapter uses: the
version query and the compilation. The scenario comes from the environment,
so that a test asks for a version, for a failure, or for a timeout without
a second binary.

Environment variables:

- `TYPCAST_FAKE_VERSION`: the version that `--version` prints.
- `TYPCAST_FAKE_VERSION_OUTPUT`: the raw output of `--version`.
- `TYPCAST_FAKE_EXIT_CODE`: the exit code of the compilation.
- `TYPCAST_FAKE_STDOUT`: the standard output of the compilation.
- `TYPCAST_FAKE_STDERR`: the standard error of the compilation.
- `TYPCAST_FAKE_OUTPUT`: the content of the output file. The value `pdf`
  writes a minimal PDF, the value `empty` writes an empty file, and every
  other value is written as it is.
- `TYPCAST_FAKE_SLEEP`: the number of seconds the fake waits before it
  exits.
- `TYPCAST_FAKE_RECORD`: the path of a JSON file that holds the arguments
  and the working directory of the fake.

Usage:

    bazel build //tests/compiler:fake_typst
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

DEFAULT_VERSION = "0.15.1"

# The smallest PDF that the adapter accepts. The adapter checks the header
# and the length of the file, and it does not read the structure.
PDF_CONTENT = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"


def record(argv: list[str]) -> None:
    """Writes the arguments and the working directory of the fake."""
    path = os.environ.get("TYPCAST_FAKE_RECORD")
    if not path:
        return
    document = {
        "argv": argv,
        "cwd": os.getcwd(),
        "files": workspace_files(),
    }
    Path(path).write_text(json.dumps(document), encoding="utf-8")


def workspace_files() -> list[str]:
    """Returns the names of the files of the working directory.

    The names are relative to the working directory and they use `/`, so that
    a test of the compiler adapter compares the same names on every
    platform.
    """
    root = Path.cwd()
    names: list[str] = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        names.append(relative + ("/" if path.is_dir() else ""))
    return names


def version() -> int:
    """Answers the version query."""
    raw = os.environ.get("TYPCAST_FAKE_VERSION_OUTPUT")
    if raw is None:
        version_value = os.environ.get("TYPCAST_FAKE_VERSION", DEFAULT_VERSION)
        raw = f"typst {version_value}"
    sys.stdout.write(raw)
    sys.stdout.write("\n")
    return 0


def compile_document(argv: list[str]) -> int:
    """Answers the compilation."""
    sleep = os.environ.get("TYPCAST_FAKE_SLEEP")
    if sleep:
        time.sleep(float(sleep))
    stdout = os.environ.get("TYPCAST_FAKE_STDOUT")
    if stdout:
        sys.stdout.write(stdout)
    stderr = os.environ.get("TYPCAST_FAKE_STDERR")
    if stderr:
        sys.stderr.write(stderr)
    exit_code = int(os.environ.get("TYPCAST_FAKE_EXIT_CODE", "0"))
    if exit_code != 0:
        return exit_code
    if len(argv) < 2:
        sys.stderr.write("the fake needs an input and an output path\n")
        return 2
    output = Path(argv[-1])
    content = os.environ.get("TYPCAST_FAKE_OUTPUT", "pdf")
    if content == "pdf":
        output.write_bytes(PDF_CONTENT)
    elif content == "empty":
        output.write_bytes(b"")
    else:
        output.write_bytes(content.encode("utf-8"))
    return 0


def main(argv: list[str]) -> int:
    """Runs the fake."""
    record(argv)
    if not argv:
        sys.stderr.write("the fake needs a command\n")
        return 2
    command = argv[0]
    if command == "--version":
        return version()
    if command == "compile":
        return compile_document(argv[1:])
    sys.stderr.write(f"unknown command '{command}'\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
