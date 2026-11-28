"""The result of one compilation.

The result holds the PDF of the document, the diagnostics of the compiler,
the version of the compiler, and the time that the invocation took. The
TypeScript SDK applies the same shape in `src/compiler/result.ts`.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from typcast.diagnostics import Diagnostic

__all__ = [
    "CompileResult",
]


@dataclass(frozen=True)
class CompileResult:
    """The result of one compilation."""

    # The bytes of the PDF, or `None` when the PDF was written to a path.
    pdf: bytes | None

    # The path of the PDF, or `None` when the PDF was returned as bytes.
    path: Path | None

    # The warnings of the compilation, including the warning of an
    # unsupported version of the compiler.
    diagnostics: tuple[Diagnostic, ...]

    # The version that the compiler reported.
    compiler_version: str

    # The wall-clock time of the invocation of the compiler, in milliseconds.
    duration_ms: int
