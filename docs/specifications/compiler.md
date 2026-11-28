# Compiler adapter

Status: IMPLEMENTED
Scope: Normative
Last updated: 2026-11-28

## Purpose

The compiler adapter discovers an installed Typst CLI, checks its version,
compiles generated Typst source in an isolated workspace, and maps the result to
a `CompileResult` or a typed error. The MVP does not bundle or install the
compiler.

## Supported compiler

| Property | Value | Status |
|---|---|---|
| Backend | Typst CLI | CONFIRMED |
| Supported range | `>=0.15.0 <0.16.0` | CONFIRMED |
| Tested version | `0.15.1` | CONFIRMED |
| Override | Explicit `allow_unsupported_typst` flag | CONFIRMED |
| Retry | None | CONFIRMED |
| Default timeout | 60 seconds per document | CONFIRMED |

The supported range is one minor line. A new Typst minor release requires a
compatibility review, fixture compilation, and a release note before it is added
to the supported range.

## Discovery

The adapter resolves the compiler in this order:

1. The explicit `typst_path` configuration value.
2. The `typst` executable on `PATH`.

Rules:

- An explicit path must point to an executable file.
- On Windows, the adapter accepts `typst.exe` and resolves `PATHEXT`.
- The adapter does not invoke a shell.
- The adapter does not download or install the compiler.
- The adapter does not search arbitrary directories.
- A missing compiler produces `TYPCAST-COMPILER-0001`.

## Version check

The adapter runs:

```text
typst --version
```

The expected output starts with:

```text
typst 0.15.1
```

Rules:

- Parse the first semantic version in the output.
- Reject unparseable output with `TYPCAST-COMPILER-0006`.
- Reject a version outside the supported range with
  `TYPCAST-COMPILER-0002`.
- If `allow_unsupported_typst` is true, continue after recording a warning.
- The version check has a 10 second timeout.
- The detected version is recorded in `CompileResult.compiler_version` and in
  release metadata.

## Compilation

Command shape:

```text
typst compile --root <workspace> --format pdf --diagnostic-format short --package-cache-path <workspace>/package-cache <input> <output>
```

Rules:

- Pass arguments as an array, never as a shell string.
- Set the working directory to the workspace.
- Set `--root` to the workspace so that absolute paths cannot escape it.
- Use `--format pdf` explicitly.
- Use `--diagnostic-format short` for parseable diagnostics.
- Point the package cache at the workspace, so that every package artifact
  stays inside the workspace and is removed with it.
- Do not pass user-controlled flags.
- Do not enable `--open`.
- Do not enable experimental features.
- Do not fetch Typst packages.
- Capture stdout and stderr separately.
- Apply the configured timeout.
- On timeout, terminate the process and produce
  `TYPCAST-COMPILER-0003`.
- On a non-zero exit, produce `TYPCAST-COMPILER-0004` with the raw output.
- On a zero exit, verify that the output file exists, is non-empty, and starts
  with `%PDF-`.
- If the output is missing or invalid, produce `TYPCAST-COMPILER-0005`.

## Workspace

```mermaid
flowchart LR
  A["Document model"] --> B["Emitter"]
  B --> C["document.typ"]
  D["assetRoot"] --> E["Validated asset copy"]
  C --> F["Temporary workspace"]
  E --> F
  F --> G["typst compile --root workspace"]
  G --> H["PDF in workspace"]
  H --> I["Bytes or atomic output path"]
```

The adapter creates a unique temporary directory for each compilation. The
workspace contains:

```text
workspace/
  document.typ
  figures/
  modules/
  packages/
  package-cache/
  output.pdf
```

Rules:

- Asset paths are copied preserving their relative structure.
- Module paths are copied preserving their relative structure.
- Duplicate normalized paths are copied once.
- The workspace is removed after success or failure.
- The output is read into memory or copied to the requested path before cleanup.
- The workspace path is not exposed as an absolute path in the `.typ` file.
- The adapter does not reuse a workspace across documents.

## Output handling

- If `output_path` is omitted, return PDF bytes in `CompileResult.pdf` and leave
  `CompileResult.path` unset.
- If `output_path` is provided, write the PDF atomically, return the path, and
  leave `CompileResult.pdf` unset.
- Create parent directories for the output path.
- Write to a temporary file in the destination directory and rename it into
  place.
- On failure, do not leave a partial PDF at the requested path.
- If the destination cannot be written, produce `TYPCAST-IO-0005`.

The overwrite policy for an existing destination is `CONFIRMED` as atomic
overwrite. A future option may require explicit confirmation.

## Diagnostics

Typst short diagnostics use this shape:

```text
<path>:<line>:<column>: <severity>: <message>
```

The adapter:

- Maps `error` to `TYPCAST-COMPILER-0004`.
- Maps `warning` to a warning diagnostic with the same compiler code family.
- Extracts the file, line, and column into `Diagnostic.location`.
- Stores the raw line in `Diagnostic.details.raw`.
- Stores the exit code in `Diagnostic.details.exit_code`.
- Normalizes extended Windows paths for display.
- Preserves the compiler message without translation.
- Does not treat a warning as a failed compilation.

If a line cannot be parsed, the adapter still returns a compiler diagnostic with
the raw stderr in `details.raw` and no location.

## Security

- The compiler runs with the permissions of the calling process.
- `--root` limits Typst path access to the workspace.
- Raw Typst is trusted input; the adapter does not sandbox arbitrary Typst code.
- The adapter does not use a shell.
- The adapter does not fetch packages.
- Applications that accept untrusted raw Typst must add an external sandbox.
- The adapter does not read environment variables other than those needed to
  resolve the executable and temporary directory.
- The adapter does not log document content by default.

## Current state

Both SDKs implement the adapter. The Python SDK holds it under
`packages/python/src/typcast/compiler/`, the TypeScript SDK under
`packages/typescript/src/compiler/`, and both expose `compile_pdf()` and
`write_pdf()` in Python and `compilePdf()` and `writePdf()` in TypeScript. The
decision is recorded in ADR-0030.

The tests use the fake compiler of `tests/compiler/fake_typst.py`, so they run
without a Typst installation. The local development machine has `typst 0.15.1`,
which is the tested version.

## Requirements

| ID | Requirement | Status | Verification |
|---|---|---|---|
| COMP-001 | The adapter MUST use the Typst CLI as the only MVP backend. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the command cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| COMP-002 | The adapter MUST resolve an explicit path before `PATH`. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the discovery cases of both SDKs. |
| COMP-003 | The adapter MUST NOT bundle or install Typst. | IMPLEMENTED | `packages/python/src/typcast/compiler/` and `packages/typescript/src/compiler/` hold no download and no installer; the SDK manifests carry no dependency on Typst. |
| COMP-004 | The adapter MUST check the compiler version before compilation. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the version cases of both SDKs. |
| COMP-005 | The adapter MUST reject unsupported versions unless overridden. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the unsupported-version cases of both SDKs, and the fixtures of `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| COMP-006 | The adapter MUST invoke the compiler without a shell. | IMPLEMENTED | `packages/python/src/typcast/compiler/process.py` and `packages/typescript/src/compiler/process.ts` pass the arguments as an array and never name a shell; the command cases of both SDKs. |
| COMP-007 | The adapter MUST set `--root` to the workspace. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the command cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| COMP-008 | The adapter MUST use `--diagnostic-format short`. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the command cases of both SDKs. |
| COMP-009 | The adapter MUST apply a configurable timeout. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the timeout cases of both SDKs. |
| COMP-010 | The adapter MUST terminate the compiler on timeout. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the timeout cases of both SDKs. |
| COMP-011 | The adapter MUST map non-zero exits to `TYPCAST-COMPILER-0004`. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the failure cases of both SDKs, and the fixtures of `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| COMP-012 | The adapter MUST map missing output to `TYPCAST-COMPILER-0005`. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the output cases of both SDKs. |
| COMP-013 | The adapter MUST validate the PDF header. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the output cases of both SDKs. |
| COMP-014 | The adapter MUST copy assets into the workspace. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the workspace cases of both SDKs, and the fixtures of `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| COMP-015 | The adapter MUST clean the workspace after use. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the workspace cases of both SDKs. |
| COMP-016 | The adapter MUST write output atomically. | IMPLEMENTED | `packages/python/src/typcast/compiler/adapter.py` and `packages/typescript/src/compiler/adapter.ts` write a temporary file in the directory of the output and rename it into place; the output cases of both SDKs. |
| COMP-017 | The adapter MUST NOT leave partial output on failure. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the failure cases of both SDKs. |
| COMP-018 | The adapter MUST record the compiler version in the result. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the result cases of both SDKs. |
| COMP-019 | The adapter MUST parse short diagnostics when possible. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs. |
| COMP-020 | The adapter MUST preserve raw compiler output in details. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs. |
| COMP-021 | The adapter MUST NOT fetch Typst packages. | IMPLEMENTED | The command names the package cache of the workspace, and the adapter opens no socket; the command cases of both SDKs. |
| COMP-022 | The adapter MUST NOT retry automatically. | IMPLEMENTED | `//packages/python/tests:compiler_tests`; `//packages/typescript:compiler_test_run`; the failure cases of both SDKs, which count one invocation of the compiler. |

## Resolved questions

- The supported range is `>=0.15.0 <0.16.0`, and the tested version is `0.15.1`.
  A new Typst minor release needs a compatibility review before it enters the
  range.
- The timeout is a property of the call, and the configuration holds it per
  call. The MVP has no timeout per operation.
- The adapter exposes no pluggable compiler backend interface. The Typst CLI is
  the only backend of the MVP.
- The output overwrites an existing destination atomically. A future option may
  require an explicit confirmation.
- The adapter sets no reproducible creation timestamp for the PDF. The
  reproducibility of a PDF is a property of the compiler, not of the adapter.

## Related documents

- [Architecture overview](../architecture/overview.md)
- [SDK API](sdk-api.md)
- [Diagnostics](diagnostics.md)
- [Assets and modules](assets.md)
- [Compatibility](compatibility.md)
- [Security](../development/security.md)
