"""The compiler adapter of the document IR.

The module holds the adapter of the Python SDK. The TypeScript SDK applies
the same rules in `src/compiler/adapter.ts`, so that both SDKs compile the
same document the same way.
"""

from typcast.compiler.adapter import compile_pdf, write_pdf
from typcast.compiler.config import DEFAULT_TIMEOUT_SECONDS, CompileConfig
from typcast.compiler.discovery import (
    COMPILER_NAME,
    MAXIMUM_TYPST_VERSION,
    MINIMUM_TYPST_VERSION,
    SUPPORTED_TYPST_RANGE,
    VERSION_TIMEOUT_SECONDS,
)
from typcast.compiler.result import CompileResult

__all__ = [
    "COMPILER_NAME",
    "DEFAULT_TIMEOUT_SECONDS",
    "MAXIMUM_TYPST_VERSION",
    "MINIMUM_TYPST_VERSION",
    "SUPPORTED_TYPST_RANGE",
    "VERSION_TIMEOUT_SECONDS",
    "CompileConfig",
    "CompileResult",
    "compile_pdf",
    "write_pdf",
]
