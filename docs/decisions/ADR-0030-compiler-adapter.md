# ADR-0030: The compiler adapter of the document IR

Status: Accepted
Date: 2026-11-28
Supersedes: none
Superseded by: none

## Context

The two SDKs could build a document, validate it, emit its Typst source, and
resolve the assets that the document names, but they could not turn a document
into a PDF. The specification of the compiler named the backend, the rules of
the discovery, the rules of the version check, the shape of the command, the
layout of the workspace, the handling of the output, and the mapping of the
diagnostics, but no implementation existed. A caller that wanted a PDF had to
invoke Typst itself, which meant that every caller repeated the rules of the
workspace and of the command, and that a caller that built the command wrongly
could run the compiler outside of the directory of its assets.

The decisions of the adapter were open, and each of them changes the behavior of
a compilation:

- The shape of the public API: a method on the document, a free function, or a
  builder of its own.
- The place of the compiler path, of the asset root, and of the timeout: an
  argument of the call, a configuration object, or an environment variable.
- The moment of the validation of the document: at the build, at the emission,
  or at the compilation.
- The behavior of a warning of the compiler and of a version outside the
  supported range.
- The diagnostics of a failure. A missing compiler, an unsupported version, a
  timeout, and a failed compilation need a code and a phase, so that a caller
  can handle the failure without reading the message.

The SDKs are dependency-free by contract (`REPO-003`), and the adapter needs the
process control and the file system of the host. The Python SDK uses the
standard library, and the TypeScript SDK uses the built-in modules of Node.js,
so neither SDK gains a third-party dependency.

## Decision

Give both SDKs a compiler adapter that discovers an installed Typst CLI, checks
its version, compiles the emitted source in an isolated workspace, and returns
the PDF of the document.

- The public API is the free function `compile_pdf(document, output_path=None,
  config=None)` in Python and `compilePdf(document, options?)` in TypeScript,
  with the configuration `CompileConfig(typst_path, asset_root,
  timeout_seconds=60.0, allow_unsupported_typst=False)` and the options
  `CompileOptions { typstPath, assetRoot, outputPath, timeoutMs,
  allowUnsupportedTypst }`. The document also exposes the method
  `Document.compile_pdf()` and `Document.compilePdf()`, and the function
  `write_pdf(document, path, config=None)` and `writePdf(document, path,
  options?)`.
- The compiler path, the asset root, and the timeout are taken per call, and
  they are never stored in the document. A configuration of another type raises
  `ApiUsageError` with `TYPCAST-API-0001` and the path `/config`.
- The adapter resolves the compiler in the order of the specification: the
  explicit path of the configuration first, and the `typst` executable of the
  `PATH` of the process second. The adapter never searches another directory,
  never installs the compiler, and never invokes a shell.
- The adapter checks the version before the compilation. A version outside the
  range `>=0.15.0 <0.16.0` raises `CompileError` with
  `TYPCAST-COMPILER-0002`, and the flag `allow_unsupported_typst` turns that
  failure into a warning.
- The adapter validates the document again before it compiles it, so that a
  document that breaks a semantic rule is reported with the diagnostic of the
  rule instead of reaching the compiler.
- The adapter compiles the emitted source in a unique temporary workspace that
  holds `document.typ`, the copied assets, `packages/`, `package-cache/`, and
  `output.pdf`. It invokes the compiler without a shell, with the arguments as
  an array, with the working directory set to the workspace, and with `--root`
  set to the workspace. It removes the workspace after the compilation, whether
  the compilation succeeded or failed.
- The asset root is required only when the document names an image or a module.
  A document without assets compiles without one, and a document with assets and
  without a root raises `ConfigError` with `TYPCAST-CONFIG-0001` and the path
  `/asset_root`.
- The adapter reports its failures with the family `TYPCAST-COMPILER-*` and the
  phase `compiler`. `TYPCAST-COMPILER-0001` names a compiler that was not
  found, `TYPCAST-COMPILER-0002` a version outside the supported range,
  `TYPCAST-COMPILER-0003` a timeout, `TYPCAST-COMPILER-0004` a non-zero exit,
  `TYPCAST-COMPILER-0005` an output that is missing, empty, or invalid, and
  `TYPCAST-COMPILER-0006` a version output that could not be parsed. The codes
  are the ones that the diagnostics specification already reserved, so no new
  number is needed.
- The timeout of the compilation is 60 seconds by default, and the timeout of
  the version check is 10 seconds. A timeout that is not a positive finite
  number raises `ConfigError` with `TYPCAST-CONFIG-0002`, and a compiler path
  that names no executable file raises `ConfigError` with
  `TYPCAST-CONFIG-0003`.
- The result holds the bytes of the PDF or the path of the PDF, never both. The
  output is written atomically, so a failure leaves no partial PDF at the
  requested path, and a destination that cannot be written raises `AssetError`
  with `TYPCAST-IO-0005`.
- A warning of the compiler and the warning of an unsupported version never
  fail the compilation. They are reported in the diagnostics of the result.
- The fixtures are shared. The manifest that names the cases lives under
  `tests/fixtures/compiler/`, the fake compiler lives under `tests/compiler/`,
  and both SDKs read them, so a drift in the command or in the diagnostics fails
  one of the two contract targets.

## Consequences

- A caller can turn a document into a PDF with the package it already installs,
  and the result is the same in both SDKs, because both read the same manifest.
- The rules of the command, of the workspace, and of the version live in one
  place in each SDK.
- The compiler runs with `--root` set to the workspace, so it reads no file of
  the asset root and no file of the host outside of the workspace.
- The adapter needs the Typst CLI on the host. A caller without the CLI gets
  `TYPCAST-COMPILER-0001`, and the SDKs neither bundle nor install the
  compiler.
- The adapter adds a dependency of both SDKs on the process control and the
  file system of the host, and it adds no third-party dependency.
- The TypeScript SDK exposes no Node.js type in its public API, and it carries
  minimal declarations of the built-in modules it uses, because the repository
  pins no `@types/node`.
- The workspace is removed in every case, so a caller cannot read the emitted
  source or the copied assets of a compilation afterwards.
- The timeout is a property of the call, so two compilations of one process can
  use two timeouts.
- The version range is one minor line, so a new Typst minor release needs a
  compatibility review before it enters the range.

## Alternatives considered

| Alternative | Reason rejected |
|---|---|
| The builder compiles the document | The builder constructs a document, and a document is valid without a compiler on the host. The compilation is an operation of its own, with its own configuration. |
| The compiler path in an environment variable | The path is a property of the call, not of the process. Two documents of one process can use two compilers, and an environment variable would make the result of a call depend on the state of the process. |
| The adapter infers the asset root from the working directory | A document that names `figures/revenue.png` would compile against a different file in every directory, and the result of a call would depend on the place of the call. The root stays explicit, as ADR-0029 decided. |
| The adapter validates the document once, at the build | The document can change between the build and the compilation, so the compilation validates it again, as the emission already does. |
| The adapter passes the workspace of the caller to the compiler | The compiler would read the files of the host outside of the document. The adapter owns the workspace, sets `--root` to it, and removes it. |
| A new code family for the compiler | The diagnostics specification already reserved the family `TYPCAST-COMPILER-*` for the lifecycle of the compiler. A new family would renumber the codes of the catalog. |
| The adapter retries a failed compilation | A retry hides a failure of the document and doubles the time of a call. The specification forbids it, and the adapter does not retry. |

## References

- `docs/specifications/compiler.md`
- `docs/specifications/sdk-api.md`
- `docs/specifications/diagnostics.md`
- `docs/specifications/assets.md`
- `COMP-001` to `COMP-022`, `API-008`, `API-012`, `API-013`, `API-014`,
  `API-023`, `API-032`, `DIAG-007`, `DIAG-008`, `DIAG-022`, `TEST-037`
- [ADR-0006](ADR-0006-typst-cli-adapter.md)
- [ADR-0012](ADR-0012-explicit-asset-root-and-raw.md)
- [ADR-0017](ADR-0017-resource-limits.md)
- [ADR-0028](ADR-0028-typst-emitter.md)
- [ADR-0029](ADR-0029-asset-layer.md)
