"""The compiler adapter of the document IR.

The adapter discovers the Typst compiler, checks its version, compiles the
emitted source in an isolated workspace, and returns the PDF of the document.
The TypeScript SDK applies the same rules in `src/compiler/adapter.ts`, so
that both SDKs compile the same document the same way.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any, NoReturn, Sequence

from typcast.api import require_api_instance
from typcast.assets import AssetConfig, resolve_assets, stage_assets
from typcast.compiler.config import CompileConfig
from typcast.compiler.discovery import (
    COMPILER_NAME,
    SUPPORTED_TYPST_RANGE,
    VERSION_TIMEOUT_SECONDS,
    find_compiler,
    parse_version,
    version_is_supported,
)
from typcast.compiler.process import ProcessResult, run_process
from typcast.compiler.result import CompileResult
from typcast.compiler.workspace import (
    Workspace,
    create_workspace,
    remove_workspace,
    write_source,
)
from typcast.diagnostics import (
    CODE_COMPILER_BAD_VERSION,
    CODE_COMPILER_FAILED,
    CODE_COMPILER_INVALID_OUTPUT,
    CODE_COMPILER_NOT_FOUND,
    CODE_COMPILER_TIMEOUT,
    CODE_COMPILER_UNSUPPORTED,
    CODE_INVALID_ASSET_ROOT,
    CODE_OUTPUT_NOT_WRITTEN,
    CompileError,
    Diagnostic,
    SEVERITY_ERROR,
    SEVERITY_WARNING,
    ValidationError,
    compiler_diagnostic,
    raise_compiler,
    raise_config,
    raise_io,
    safe_value,
)
from typcast.models.blocks import Image
from typcast.models.document import Document

__all__ = [
    "compile_pdf",
    "write_pdf",
]

# The pattern of a short diagnostic of the Typst compiler. The file of the
# diagnostic may hold a colon, because a path of Windows holds a drive
# letter, so the pattern takes the last pair of numbers of the line.
_SHORT_DIAGNOSTIC = re.compile(
    r"^(?P<file>.+):(?P<line>\d+):(?P<column>\d+):\s+"
    r"(?P<severity>error|warning):\s+(?P<message>.*)$"
)

# The header of every PDF file.
_PDF_HEADER = b"%PDF-"


def compile_pdf(
    document: Document,
    output_path: Path | str | None = None,
    config: CompileConfig | None = None,
) -> CompileResult:
    """Compiles a document and returns the PDF.

    The function validates the document again before it compiles it, it
    resolves the assets that the document names, it compiles the emitted
    source in a temporary workspace, and it removes the workspace before it
    returns. When `output_path` is given, the PDF is written to that path
    atomically, and the result holds no bytes. Otherwise the result holds the
    bytes of the PDF.
    """
    require_api_instance(document, Document, "/document", "Document")
    settings = _checked_config(config)
    target = _checked_output_path(output_path)
    source = _emit_source(document)
    executable = find_compiler(settings.typst_path)
    version, warnings = _check_version(executable, settings)
    workspace = create_workspace()
    try:
        _stage_assets(document, settings, workspace)
        write_source(workspace, source)
        started = time.monotonic()
        result = run_process(
            executable,
            _compile_arguments(workspace),
            workspace.root,
            settings.timeout_seconds,
        )
        duration_ms = int((time.monotonic() - started) * 1000)
        diagnostics = _parse_diagnostics(result.stderr, result.exit_code, workspace)
        _raise_failure(result, diagnostics, settings.timeout_seconds)
        content = _read_output(workspace)
        if target is None:
            return CompileResult(
                pdf=content,
                path=None,
                diagnostics=warnings + _warnings(diagnostics),
                compiler_version=version,
                duration_ms=duration_ms,
            )
        _write_output(target, content)
        return CompileResult(
            pdf=None,
            path=target,
            diagnostics=warnings + _warnings(diagnostics),
            compiler_version=version,
            duration_ms=duration_ms,
        )
    finally:
        remove_workspace(workspace)


def write_pdf(
    document: Document,
    path: Path | str,
    config: CompileConfig | None = None,
) -> CompileResult:
    """Compiles a document and writes the PDF to a path.

    The function writes the PDF atomically, and it leaves no partial file at
    the path when the compilation fails.
    """
    return compile_pdf(document, path, config)


def _checked_config(config: CompileConfig | None) -> CompileConfig:
    """Returns the configuration of the compilation after checking its type."""
    if config is None:
        return CompileConfig()
    return require_api_instance(config, CompileConfig, "/config", "CompileConfig")


def _checked_output_path(value: Any) -> Path | None:
    """Returns the path of the PDF after checking its type."""
    if value is None:
        return None
    if isinstance(value, str):
        if value == "":
            _raise_invalid_output_path(value)
        return Path(value)
    if isinstance(value, os.PathLike):
        return Path(os.fspath(value))
    _raise_invalid_output_path(value)


def _raise_invalid_output_path(value: Any) -> NoReturn:
    """Raises the diagnostic of an output path of an unexpected type."""
    from typcast.diagnostics import CODE_INVALID_ARGUMENT, raise_api

    raise_api(
        CODE_INVALID_ARGUMENT,
        "'/output_path' must be a path.",
        "/output_path",
        {"expected": "a path", "value": safe_value(value)},
    )


def _emit_source(document: Document) -> str:
    """Returns the Typst source of a validated document.

    The function runs the semantic validation engine and raises a validation
    error when the engine reports an error, so that the adapter never
    compiles a document that breaks a rule.
    """
    from typcast.emitter import emit_source

    diagnostics = document.validate()
    errors = tuple(
        diagnostic for diagnostic in diagnostics if diagnostic.severity == SEVERITY_ERROR
    )
    if errors:
        raise ValidationError(errors[0].message, errors)
    return emit_source(document)


def _stage_assets(
    document: Document,
    settings: CompileConfig,
    workspace: Workspace,
) -> None:
    """Copies the assets that the document names into the workspace.

    A document that names no image and no module needs no asset root, and the
    adapter compiles it without one.
    """
    if not _has_assets(document):
        return
    if settings.asset_root is None:
        raise_config(
            CODE_INVALID_ASSET_ROOT,
            "'/asset_root' is required when the document names an image or "
            "a module.",
            "/asset_root",
            {"reason": "missing"},
        )
    plan = resolve_assets(document, AssetConfig(asset_root=settings.asset_root))
    stage_assets(plan, workspace.root)


def _has_assets(document: Document) -> bool:
    """Returns whether a document names an image or a module."""
    if document.modules:
        return True
    return any(isinstance(block, Image) for block in document.contents)


def _compile_arguments(workspace: Workspace) -> list[str]:
    """Returns the arguments of the compilation.

    The arguments are passed as an array, so that the adapter never invokes
    a shell. The root of the compilation is the workspace, so that the
    compiler cannot read a file outside of it, and the cache of the packages
    is the cache of the workspace, so that every package artifact is removed
    with the workspace.
    """
    return [
        "compile",
        "--root",
        str(workspace.root),
        "--format",
        "pdf",
        "--diagnostic-format",
        "short",
        "--package-cache-path",
        str(workspace.package_cache),
        str(workspace.document),
        str(workspace.output),
    ]


def _check_version(
    executable: Path,
    settings: CompileConfig,
) -> tuple[str, tuple[Diagnostic, ...]]:
    """Returns the version of the compiler and the warnings of the check.

    The function raises a compiler error when the compiler reports no
    version, when the version is outside the supported range, and when the
    query fails.
    """
    result = run_process(
        executable,
        ["--version"],
        Path.cwd(),
        VERSION_TIMEOUT_SECONDS,
    )
    if result.timed_out:
        raise_compiler(
            CODE_COMPILER_TIMEOUT,
            f"'{COMPILER_NAME} --version' timed out after "
            f"{int(VERSION_TIMEOUT_SECONDS)} seconds.",
            None,
            {"timeout_ms": int(VERSION_TIMEOUT_SECONDS * 1000)},
        )
    if result.error is not None:
        raise_compiler(
            CODE_COMPILER_NOT_FOUND,
            f"'{executable}' could not be started.",
            None,
            {"path": str(executable)},
        )
    if result.exit_code != 0:
        raise_compiler(
            CODE_COMPILER_FAILED,
            f"'{COMPILER_NAME} --version' exited with the status "
            f"{result.exit_code}.",
            None,
            {"raw": result.stderr, "exit_code": result.exit_code},
        )
    version = parse_version(result.stdout)
    if version is None:
        version = parse_version(result.stderr)
    if version is None:
        raise_compiler(
            CODE_COMPILER_BAD_VERSION,
            f"'{COMPILER_NAME} --version' printed output that holds no "
            "version.",
            None,
            {"raw": result.stdout},
        )
    text = ".".join(str(part) for part in version)
    if version_is_supported(version):
        return text, ()
    if settings.allow_unsupported_typst:
        warning = compiler_diagnostic(
            CODE_COMPILER_UNSUPPORTED,
            f"'{COMPILER_NAME} {text}' is outside the supported range "
            f"'{SUPPORTED_TYPST_RANGE}'.",
            None,
            {"version": text, "supported": SUPPORTED_TYPST_RANGE},
            severity=SEVERITY_WARNING,
        )
        return text, (warning,)
    raise_compiler(
        CODE_COMPILER_UNSUPPORTED,
        f"'{COMPILER_NAME} {text}' is outside the supported range "
        f"'{SUPPORTED_TYPST_RANGE}'.",
        None,
        {"version": text, "supported": SUPPORTED_TYPST_RANGE},
    )


def _parse_diagnostics(
    stderr: str,
    exit_code: int | None,
    workspace: Workspace,
) -> tuple[Diagnostic, ...]:
    """Returns the diagnostics of the short output of the compiler.

    The function parses every line that holds a short diagnostic. A line
    that the parser does not understand is left out, and the raw output of
    the compiler is kept in the details of the diagnostic of the failure.
    """
    diagnostics: list[Diagnostic] = []
    for line in stderr.splitlines():
        match = _SHORT_DIAGNOSTIC.match(line.strip())
        if match is None:
            continue
        severity = (
            SEVERITY_ERROR
            if match.group("severity") == "error"
            else SEVERITY_WARNING
        )
        diagnostics.append(
            compiler_diagnostic(
                CODE_COMPILER_FAILED,
                match.group("message"),
                None,
                {"raw": line, "exit_code": exit_code},
                severity=severity,
                location={
                    "file": _display_path(match.group("file"), workspace),
                    "line": int(match.group("line")),
                    "column": int(match.group("column")),
                },
            )
        )
    return tuple(diagnostics)


def _warnings(diagnostics: Sequence[Diagnostic]) -> tuple[Diagnostic, ...]:
    """Returns the warnings of the compilation."""
    return tuple(
        diagnostic for diagnostic in diagnostics if diagnostic.severity == SEVERITY_WARNING
    )


def _raise_failure(
    result: ProcessResult,
    diagnostics: Sequence[Diagnostic],
    timeout_seconds: float,
) -> None:
    """Raises the error of a compilation that failed.

    The function raises nothing when the compilation succeeded. A process
    that ran out of time is a failure of its own, and a process that could
    not be started is a missing compiler.
    """
    if result.timed_out:
        raise_compiler(
            CODE_COMPILER_TIMEOUT,
            f"'{COMPILER_NAME} compile' timed out after {timeout_seconds} "
            "seconds.",
            None,
            {"timeout_ms": int(timeout_seconds * 1000)},
        )
    if result.error is not None:
        raise_compiler(
            CODE_COMPILER_NOT_FOUND,
            "the compiler could not be started.",
            None,
            {"reason": result.error},
        )
    if result.exit_code == 0:
        return
    errors = [
        diagnostic for diagnostic in diagnostics if diagnostic.severity == SEVERITY_ERROR
    ]
    if not errors:
        errors = [
            compiler_diagnostic(
                CODE_COMPILER_FAILED,
                f"'{COMPILER_NAME} compile' exited with the status "
                f"{result.exit_code}.",
                None,
                {"raw": result.stderr, "exit_code": result.exit_code},
            )
        ]
    ordered = errors + list(_warnings(diagnostics))
    raise CompileError(ordered[0].message, tuple(ordered))


def _read_output(workspace: Workspace) -> bytes:
    """Returns the PDF of the compilation.

    The output must exist, it must not be empty, and it must start with the
    header of a PDF file.
    """
    try:
        content = workspace.output.read_bytes()
    except OSError:
        raise_compiler(
            CODE_COMPILER_INVALID_OUTPUT,
            f"'{COMPILER_NAME} compile' produced no output file.",
            None,
            {"path": workspace.output.name},
        )
    if not content:
        raise_compiler(
            CODE_COMPILER_INVALID_OUTPUT,
            f"'{COMPILER_NAME} compile' produced an empty output file.",
            None,
            {"path": workspace.output.name},
        )
    if not content.startswith(_PDF_HEADER):
        raise_compiler(
            CODE_COMPILER_INVALID_OUTPUT,
            f"'{COMPILER_NAME} compile' produced an output file that is not "
            "a PDF.",
            None,
            {"path": workspace.output.name},
        )
    return content


def _write_output(path: Path, content: bytes) -> None:
    """Writes the PDF to its path atomically.

    The function writes a temporary file in the directory of the output and
    renames it into place, so that a failure never leaves a partial PDF at
    the requested path.
    """
    parent = path.parent if str(path.parent) else Path(".")
    temporary = parent / f".{path.name}.{os.getpid()}.tmp"
    try:
        parent.mkdir(parents=True, exist_ok=True)
        temporary.write_bytes(content)
        os.replace(temporary, path)
    except OSError as error:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise_io(
            CODE_OUTPUT_NOT_WRITTEN,
            f"'{path}' could not be written: {_reason(error)}.",
            None,
            {"path": str(path)},
        )


def _display_path(value: str, workspace: Workspace) -> str:
    """Returns the path of a diagnostic of the compiler.

    The function removes the prefix of an extended path of Windows and it
    makes the path relative to the workspace when the path is inside the
    workspace.
    """
    text = value
    if text.startswith("\\\\?\\UNC\\"):
        text = "\\\\" + text[8:]
    elif text.startswith("\\\\?\\"):
        text = text[4:]
    root = str(workspace.root)
    if os.path.normcase(text).startswith(os.path.normcase(root) + os.sep):
        return text[len(root) + 1 :]
    return text


def _reason(error: OSError) -> str:
    """Returns the reason of a failure of the file system.

    The message of the error of the host holds the text of the platform, so
    the adapter reports the name of the error instead, and both SDKs report
    the same reason for the same failure.
    """
    import errno

    names = {
        errno.ENOENT: "the file does not exist",
        errno.EACCES: "the file cannot be written",
        errno.EPERM: "the file cannot be written",
        errno.EEXIST: "the file already exists",
        errno.ENOTDIR: "a segment of the path is not a directory",
        errno.EISDIR: "the path is a directory",
        errno.ENAMETOOLONG: "the path is too long",
        errno.ENOSPC: "the device is full",
        errno.EROFS: "the device is read only",
    }
    code = error.errno
    if code in names:
        return names[code]
    return "the file system refused the operation"
