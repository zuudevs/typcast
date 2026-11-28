# ADR-0029: The asset layer of the document IR

Status: Accepted
Date: 2026-11-28
Supersedes: none
Superseded by: none

## Context

The two SDKs could build a document, validate it, and emit its Typst source,
but they could not resolve the images and the modules that a document names.
The emitter writes the path of an image and the path of a module as a relative
path, so the file that the path names must exist in the directory in which the
compiler runs. The specification of the assets named the rules of the paths,
the rules of the root, the limits, and the layout of the workspace, but no
implementation existed. A caller that wanted a document with an image had to
resolve the path itself, which meant that every caller repeated the rules of
the path, and a caller that resolved the path wrongly could read a file outside
the directory of its assets.

The decisions of the layer were open, and each of them changes the behavior of
the resolution:

- The shape of the public API: a method on the document, a free function, or a
  builder of its own.
- The place of the root: an argument of the resolution, a configuration object,
  or an environment variable.
- The moment of the check: at the build, at the emission, or at the resolution
  of the assets.
- The diagnostics of a failure. A path that is not safe needs a code and a
  phase, so that a caller can handle the failure without reading the message.

The SDKs are dependency-free by contract (`REPO-003`), and the layer needs the
file system of the host. The Python SDK uses the standard library, and the
TypeScript SDK uses the built-in modules of Node.js, so neither SDK gains a
third-party dependency.

## Decision

Give both SDKs an asset layer that resolves the files that a document
references against an explicit root, and that copies them into a workspace that
mirrors their relative paths.

- The public API is the free function `resolve_assets(document, config)` in
  Python and `resolveAssets(document, options)` in TypeScript, with the
  configuration `AssetConfig(asset_root)` and the options
  `AssetOptions { assetRoot }`. The function returns a plan that holds the
  absolute real path of the root and the resolved files, in the order of the
  document.
- The second public function is `stage_assets(plan, destination)` and
  `stageAssets(plan, destination)`. It copies the files of the plan into the
  workspace and mirrors their relative paths, so that the emitted source names
  them the same way.
- The root is explicit. The layer never infers it from the working directory
  and never reads it from the document. A root that is missing, that is not a
  directory, or that the process cannot read raises `ConfigError` with
  `TYPCAST-CONFIG-0001` and the path `/asset_root`.
- The layer resolves the paths against the rules of
  `docs/specifications/assets.md`: the path is relative, it uses `/`, it holds
  no drive letter, no UNC prefix, no URI scheme, no empty segment, no `.`
  segment, no `..` segment, and no control character, and it is at most 1024
  characters. The separator of Windows is normalized to `/`.
- The layer resolves the real path of every file, follows the symbolic links,
  and checks that the result stays inside the real root. A link that points
  outside the root is a traversal.
- The layer reports its failures with the family `TYPCAST-IO-*` and the phase
  `io`. `TYPCAST-IO-0001` names a file that does not exist, `TYPCAST-IO-0002`
  a traversal, `TYPCAST-IO-0003` a path that is not a safe relative path,
  `TYPCAST-IO-0004` a file that cannot be read or a limit that is broken,
  `TYPCAST-IO-0005` an output that cannot be written, and `TYPCAST-IO-0006` a
  directory or a special file. The codes are the ones that the diagnostics
  specification already reserved, so no new number is needed.
- The limits are fixed values: 1024 characters of a path, 50 MiB of an image,
  10 MiB of a module, and 500 MiB of all the assets of one document. They are
  not configurable. A limit violation is `TYPCAST-IO-0004` with the limit in
  the details.
- The layer copies only the files that the document references, and it copies a
  path that two nodes name once. Two files that normalize to the same
  destination are a conflict and produce `TYPCAST-IO-0004`.
- The layer neither invokes the compiler nor removes the workspace. The
  compiler adapter does both, and it arrives with the next change.
- The fixtures are shared. The files of the asset root and the manifest that
  names the cases live under `tests/fixtures/assets/`, and both SDKs read them,
  so a drift in the rules of the path or in the diagnostics fails one of the two
  contract targets.

## Consequences

- A caller can resolve the assets of a document and stage them in a workspace
  with the package it already installs, and the result is the same in both
  SDKs, because both read the same manifest.
- The rules of the path live in one place in each SDK, and the specification
  names the characters they cover.
- A document that names a file outside the root fails with a diagnostic of the
  family `TYPCAST-IO-*` instead of reading the file.
- The layer holds no state between two calls, and the configuration is never
  stored in the document.
- The layer adds a dependency of the TypeScript SDK on the built-in modules of
  Node.js, and it adds no third-party dependency.
- The limits are fixed, so a caller that needs another limit has no way to ask
  for it. A future release that exposes them needs a schema review and an
  emitter review, because the limits are part of the validated contract.
- The workspace holds the files of the document and no other, so the compiler
  runs with `--root` set to the workspace and reads no file of the asset root.
- The layer leaves the workspace on the disk when it fails, so the compiler
  adapter removes the workspace in every case.

## Alternatives considered

| Alternative | Reason rejected |
|---|---|
| The builder resolves the assets | The builder can construct a document without assets, and a document that names an image is valid without the files. The root is required when the assets are resolved or when the document is compiled, not when it is built. |
| The root in an environment variable | The root is a property of the call, not of the process. Two documents of one process can use two roots, and an environment variable would make the result of a call depend on the state of the process. |
| The root inferred from the working directory | A document that names `figures/revenue.png` would resolve to a different file in every directory, and the result of a call would depend on the place of the call. |
| The layer reads the whole root into the workspace | The workspace would hold files that the document does not name, and the compiler could read them through a raw node. The layer copies the referenced files only. |
| The layer checks the path in the semantic engine | The rule of the path needs the file system, and the semantic engine is a pure function of the document. The engine stays pure, and the layer holds the rule. |
| A new code family for the assets | The diagnostics specification already reserved the family `TYPCAST-IO-*` for the files and the assets. A new family would renumber the codes of the catalog. |
| The limits in the configuration of the call | The limits are part of the validated contract, and a limit that a caller can change would make the contract of the layer depend on the call. A future release may expose them after a schema review. |

## References

- `docs/specifications/assets.md`
- `docs/specifications/sdk-api.md`
- `docs/specifications/diagnostics.md`
- `ASSET-001` to `ASSET-020`, `API-031`, `DIAG-021`, `TEST-036`
- [ADR-0012](ADR-0012-explicit-asset-root-and-raw.md)
- [ADR-0017](ADR-0017-resource-limits.md)
- [ADR-0028](ADR-0028-typst-emitter.md)
