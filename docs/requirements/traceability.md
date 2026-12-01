# Requirements traceability

Status: CONFIRMED
Scope: Normative
Last updated: 2026-12-01

## Purpose

This index connects requirements to their source documents, verification
methods, and implementation status. It is the entry point for release reviews and
change impact analysis.

## Requirement families

| Family | Source | Range | Primary verification |
|---|---|---|---|
| Product | `product/vision-and-scope.md` | `PRD-001` to `PRD-017` | Release review, integration tests. |
| Use cases | `product/use-cases.md` | Journey IDs `UC-001` to `UC-004`; acceptance criteria `AC-001` to `AC-018`; requirements `UCR-001` to `UCR-007` | Example and integration tests. |
| Architecture | `architecture/overview.md` | `ARC-001` to `ARC-015` | Design review, parity tests. |
| Repository | `architecture/repository.md` | `REPO-001` to `REPO-012` | Bazel build, dependency review. |
| Document IR | `specifications/document-ir.md` | `IR-001` to `IR-024` | Schema and contract tests. |
| Nodes | `specifications/nodes.md` | `NODE-001` to `NODE-025` | Golden and emitter tests. |
| Schema | `specifications/schema.md` | `SCH-001` to `SCH-024` | Schema lint and bundle tests. |
| SDK API | `specifications/sdk-api.md` | `API-001` to `API-033` | API and parity tests. |
| Emitter | `specifications/emitter.md` | `EMIT-001` to `EMIT-024` | Byte-level golden tests. |
| Compiler | `specifications/compiler.md` | `COMP-001` to `COMP-022` | Compiler integration tests. |
| Diagnostics | `specifications/diagnostics.md` | `DIAG-001` to `DIAG-022` | Negative and parity tests. |
| Assets | `specifications/assets.md` | `ASSET-001` to `ASSET-020` | Path and workspace tests. |
| Compatibility | `specifications/compatibility.md` | `COMPAT-001` to `COMPAT-019` | CI matrix. |
| Build | `development/build.md` | `BUILD-001` to `BUILD-023` | Bazel commands. |
| Testing | `development/testing.md` | `TEST-001` to `TEST-038` | Test inventory. |
| Benchmarking | `development/benchmarking.md` | `PERF-001` to `PERF-015` | Benchmark job. |
| CI/CD | `development/ci-cd.md` | `CI-001` to `CI-036` | Workflow review. |
| Release | `development/release.md` | `REL-001` to `REL-046` | Release checklist. |
| Security | `development/security.md` | `SEC-001` to `SEC-028` | Security review. |
| Documentation | `development/documentation.md` | `DOC-001` to `DOC-027` | Docs gate. |
| Governance | `governance/contributing.md` | `GOV-001` to `GOV-021` | Repository settings. |
| Traceability | This document | `TRACE-001` to `TRACE-005` | Review. |

## Critical end-to-end traces

| Goal | Requirements | Verification |
|---|---|---|
| Typed cross-language document builder | `PRD-008`, `ARC-001`, `IR-001`, `API-001`, `API-017` | Contract and parity tests. |
| Deterministic `.typ` output | `PRD-009`, `EMIT-001`, `EMIT-002`, `EMIT-022`, `EMIT-023`, `EMIT-024`, `API-017`, `API-030` | Byte-level golden tests. |
| PDF through Typst | `PRD-009`, `COMP-001`, `COMP-004`, `COMP-013`, `COMP-014`, `COMP-015`, `API-012`, `API-014`, `API-023`, `API-032`, `DIAG-007`, `DIAG-008`, `DIAG-022`, `TEST-021`, `TEST-022`, `TEST-037`, `REL-024` | Compiler integration and release review. |
| Two-phase validation | `PRD-013`, `API-006`, `API-008`, `API-028`, `DIAG-001` | Validation and diagnostics tests. |
| Schema contract validation | `PRD-012`, `SCH-024`, `API-029`, `DIAG-019`, `TEST-034` | Schema, instance, and contract tests. |
| Warning handling | `DIAG-011`, `API-007`, `API-012` | Warning-policy and parity tests. |
| Safe asset resolution | `ASSET-003`, `ASSET-005`, `ASSET-006`, `SEC-015`, `TEST-020`, `API-031`, `DIAG-021` | Path, symlink, and negative tests. |
| Stable diagnostics | `DIAG-002`, `DIAG-003`, `DIAG-004`, `API-016` | Diagnostics parity tests. |
| Public distribution | `PRD-015`, `REL-005`, `REL-006`, `REL-008`, `REL-037`, `REL-038`, `REL-039`, `API-033`, `TEST-038`, `CI-016` | Install tests and release check. |
| Schema distribution | `SCH-021`, `REL-029`, `REL-030`, `REL-031`, `COMPAT-019`, `CI-026` | Release check and URL verification. |
| Release artifacts | `REL-005`, `REL-006`, `REL-007`, `REL-008`, `REL-035`, `REL-037`, `REL-040`, `BUILD-014`, `BUILD-021`, `BUILD-023` | Artifact build and checksum check. |
| Apache-2.0 licensing | `PRD-016`, `SEC-001`, `SEC-002`, `REL-010`, `REL-022`, `REL-023` | Package and license checks. |
| Stable `1.0.0` gate | `PRD-017`, `REL-003`, `REL-013`, `CI-006` | Release checklist. |
| Documentation quality | `DOC-001`, `DOC-002`, `DOC-012`, `DOC-024`, `CI-014` | Docs gate and link check. |
| Vulnerability response | `SEC-003`, `SEC-024`, `SEC-025` | Policy review and release check. |

## Status summary

| Status | Meaning | Release impact |
|---|---|---|
| `CONFIRMED` | Approved requirement. | Must be satisfied for `1.0.0`. |
| `PROPOSED` | Recommended but not approved. | Must be resolved or explicitly deferred. |
| `OPEN` | Missing decision or evidence. | Must be resolved or accepted with rationale. |
| `DEFERRED` | Excluded from the MVP. | Must not block the MVP. |
| `IMPLEMENTED` | Present and verified. | Evidence must exist. |

## Open requirements

No requirement is currently undecided. Every `OPEN` or `PROPOSED` requirement
from the Phase 0 baseline was resolved on 2026-11-24. The decisions are
recorded below and in the linked ADRs.

## Resolved decisions

| Requirement | Decision | Recorded in |
|---|---|---|
| `SCH-009` | The built bundle is the authoritative artifact set; source-tree `$ref` resolution is optional. | ADR-0023 |
| `SCH-021` | A published schema is referenced by the versioned raw URL of its release tag; a `main` URL is a development reference only. | ADR-0022 |
| `SCH-020` | The schema contract is migrated to the document IR before `1.0.0`, and the ten prototype defects are closed. | `specifications/schema.md` |
| `IR-019` | The raw size limit defaults to 1 MiB and is configurable through `max_raw_bytes`. | ADR-0017 |
| `NODE-023` | The raw size limit is enforced at `build()` and again before emit. | ADR-0017 |
| `API-024` | The builder is mutable, single-document, and not thread-safe. | ADR-0015 |
| `API-025` | The npm package is ESM-only for `1.0.0`; CommonJS is deferred. | ADR-0016 |
| `API-028` | The builder takes the validation configuration per call, and the raw size limit of the build is the limit of the call. | ADR-0026 |
| `API-029` | Each SDK validates an instance against the schema contract on request, and the check is separate from the reader and from the semantic engine. | ADR-0027 |
| `DIAG-019` | The instance validation against the schema contract uses the family `TYPCAST-SCH-*` with the phase `validation`, and the keyword of the broken rule is in the details. | ADR-0027 |
| `SCH-024` | The schema contract is embedded in both SDKs as a generated source file, and each SDK validates an instance against it without a third-party dependency. | ADR-0027 |
| `TEST-034` | The schema fixtures are shared by both SDKs, and the schema contract runners compare the diagnostics of every fixture, in the order the validator reports them. | ADR-0027 |
| `API-030` | Each SDK emits the Typst source of a document with `to_typst()` and `toTypst()`, validates the document again before the emission, and reads no asset and invokes no compiler. | ADR-0028 |
| `EMIT-023` | A monospace span is emitted as the raw text of Typst, and a value that the raw text cannot hold is rejected with `TYPCAST-EMIT-0003`. | ADR-0028 |
| `EMIT-024` | A list marker at the start of a line is escaped when the marker could open a list. | ADR-0028 |
| `DIAG-020` | The emitter reports its failures with the family `TYPCAST-EMIT-*` and the phase `emit`, and both SDKs report the same diagnostic. | ADR-0028 |
| `TEST-035` | The golden Typst files are shared by both SDKs, and every valid document fixture has one. | ADR-0028 |
| `API-031` | Each SDK resolves the assets of a document against an explicit root and copies them into a workspace that mirrors their relative paths, and it takes the root per call. | ADR-0029 |
| `DIAG-021` | The asset layer reports its failures with the family `TYPCAST-IO-*` and the phase `io`, and both SDKs report the same diagnostic. | ADR-0029 |
| `TEST-036` | The asset fixtures are shared by both SDKs, and the asset contract runners compare the resolution and the diagnostics of every fixture. | ADR-0029 |
| `API-032` | Each SDK compiles a document with the Typst CLI in an isolated workspace, takes the compiler path, the asset root, the timeout, and the flag that allows an unsupported version per call, and raises `CompileError` for a failure of the compiler. | ADR-0030 |
| `DIAG-022` | The compiler adapter reports its failures with the family `TYPCAST-COMPILER-*` and the phase `compiler`, keeps the raw output and the location of the compiler, and both SDKs report the same diagnostic. | ADR-0030 |
| `TEST-037` | The compiler fixtures are shared by both SDKs, and the compiler contract runners compare the command, the workspace, and the diagnostics of every fixture. | ADR-0030 |
| `API-033` | The manifest of every package is the single source of truth of its metadata, and the repository gate rejects a manifest that misses the metadata that the release specification names. | ADR-0031 |
| `BUILD-023` | The build of the artifacts uses the builder of the repository with the standard library of Python only, and it needs no third-party build backend, no package manager, and no network access. | ADR-0031 |
| `REL-037` | The artifacts of the release are deterministic, so that the bytes and the checksum of an artifact do not depend on the platform or on the modification time of the sources. | ADR-0031 |
| `REL-038` | The release installs the artifacts in clean environments and runs a consumer against both before it publishes. | ADR-0031 |
| `REL-039` | The publishing jobs use the protected environment `release` and an identity token or a token of the environment, and the lane never publishes from a pull request. | ADR-0031 |
| `REL-040` | The GitHub Release carries the artifacts, the checksums, the bill of materials, the license, and the changelog. | ADR-0031 |
| `TEST-038` | The install tests install the wheel in a clean virtual environment and the npm package in a clean directory, and they run a consumer against both. | ADR-0031 |
| `DIAG-011` | Warnings follow the closed policy: three warning conditions, never raising, never gating a release. | ADR-0014 |
| `ASSET-017` | Asset limits are 1024-character paths, 50 MiB per image, 10 MiB per module, 500 MiB per compilation. | ADR-0017 |
| `COMPAT-008` | The supported Typst range is `>=0.15.0 <0.16.0`, tested with 0.15.1. | ADR-0018 |
| `COMPAT-016` | Linux CI proves the current `.bazelrc` starts; the symlink flag moves to a Windows-only rc file if it is rejected. | ADR-0018 |
| `COMPAT-017` | The npm package is ESM-only for `1.0.0`. | ADR-0016 |
| `COMPAT-019` | A consumer pins an exact schema release tag and does not use a floating reference. | ADR-0022 |
| `BUILD-012` | Same as `COMPAT-016`. | ADR-0018 |
| `BUILD-014` | Packaging targets are `//packages/python:wheel`, `//packages/python:sdist`, `//packages/typescript:npm_package`, and `//specs/schemas:archive`. | ADR-0022 |
| `BUILD-015` | Schema validation runs in `//specs/schemas:schema_tests` against the built bundle. | ADR-0023 |
| `BUILD-016` | Unreferenced convenience filegroups are removed; `schema_bundle` stays as the published entry point. | ADR-0022 |
| `BUILD-018` | CI builds from a clean checkout to prove reproducibility. | ADR-0018 |
| `BUILD-019` | Bazel outputs are cached per operating system, keyed by version, lockfile, and build files. | ADR-0018 |
| `TEST-014` | Coverage is critical-path based, not a numeric threshold. | ADR-0019 |
| `TEST-015` | CI does not retry failed tests; quarantined tests are reported separately. | ADR-0019 |
| `TEST-024` | Test reports are retained for 14 days. | ADR-0019 |
| `PERF-004` | Peak memory is measured on Linux only, where it is reliable. | ADR-0019 |
| `PERF-012` | Benchmark artifacts are retained for 90 days. | ADR-0019 |
| `PERF-013` | A median wall-time regression above 10 percent warns and does not fail the build. | ADR-0019 |
| `CI-024` | The matrix covers Windows and Linux, Python 3.11 to 3.14, Node.js 22 and 24, and Typst 0.15.1. | ADR-0018 |
| `CI-026` | The release lane verifies the published schema bundle, the archive of the published bundle, and the versioned raw URLs. | ADR-0022; `//scripts/tests:release_flow_tests`. |
| `REL-027` | Artifact target names are fixed as listed in `BUILD-014`. | ADR-0022 |
| `REL-028` | The SBOM is CycloneDX 1.6 JSON attached to the release. | ADR-0022 |
| `REL-029` | The canonical schema reference is the versioned raw URL under the release tag; the MVP requires no dedicated schema domain. | ADR-0022 |
| `REL-030` | The tagged release commit contains the complete published bundle under `specs/schemas/`. | ADR-0022 |
| `REL-031` | A published release tag is immutable; a correction ships in a new tag. | ADR-0022 |
| `SEC-024` | Response targets are 3 business days to acknowledge, 7 to triage, and 30 calendar days for a critical fix. | ADR-0022 |
| `SEC-025` | The SBOM is CycloneDX 1.6 JSON attached to each release. | ADR-0022 |
| `DOC-010` | Unreachable external links warn; only broken internal links block. | `development/documentation.md` |
| `GOV-006` | One pull request template at `.github/PULL_REQUEST_TEMPLATE.md` covers tests, documentation, changelog, and version impact. | `governance/contributing.md` |
| `GOV-007` | Issue templates are deferred for the MVP; an issue is a free-form report. | `governance/contributing.md` |
| `GOV-018` | The project adopts the Contributor Covenant 2.1 and adds `CODE_OF_CONDUCT.md` before public contributions. | `governance/contributing.md` |
| `GOV-021` | The template records the commands that were run and their results, and allows an inapplicable section or checkbox to be removed or marked "Not applicable". | `governance/contributing.md` |

## Implementation evidence

Only these requirements are currently `IMPLEMENTED`. Every other requirement is
a target for the MVP and is not yet verified in the repository.

| Requirement | Evidence | Verified by |
|---|---|---|
| `BUILD-010` | The generator accepts absolute input and output paths and creates the output parent directory. | Manual run documented in `development/build.md`; `test_output_parent_directory_is_created` in `//tools/codegen/tests:unit_tests`. |
| `BUILD-012` | The Linux CI run starts Bazel with the current `.bazelrc`. | The first Linux CI run passed on 2026-11-24. |
| `COMPAT-016` | The Linux CI run starts Bazel with the current `.bazelrc`. | The first Linux CI run passed on 2026-11-24. |
| `BUILD-015` | `//specs/schemas:schema_tests` validates the bundle that `//specs/schemas:schema_bundle` produces, against the rules in `specifications/schema.md`. | `//specs/schemas:schema_tests`; 6 bundle files checked, 0 violations. |
| `BUILD-017` | The documentation checks run with the hermetic Python toolchain and need no SDK installation and no network access. | `//scripts:docs_checks`; `scripts/validate_docs.py` uses the standard library only. |
| `BUILD-018` | The clean checkout build proves that the build does not depend on a warm cache or on an untracked file. | The `Clean build` job of the workflows; the first run passed. |
| `BUILD-019` | The Bazel cache is separated by operating system and keyed by the Bazel version, the lockfile, and the build files. | The cache configuration of the workflows. |
| `BUILD-016` | `//specs/schemas/templates/api/types:schema_templates` and `//specs/catalogs/enums:enum_catalogs` were removed; `schema_bundle` remains the bundle entry point. | `bazel query "rdeps(//..., //specs/schemas:schema_bundle)"` and `bazel build //...`. |
| `BUILD-021` | `//specs/schemas:archive` writes a deterministic gzip tarball: the member order, the member metadata, and the gzip header are fixed, and the bytes do not depend on the modification time of the files. | `//specs/schemas:archive`; `//tools/publish/tests:publish_tests` compares two archives byte for byte. |
| `BUILD-022` | The version that each SDK exports matches the manifest of its package. | `//scripts:repository_checks`; the version cases of `//scripts/tests:repository_tests`. |
| `SCH-011` | `read_csv_column` rejects an empty value in the selected column. | `test_empty_value_in_selected_column_reports_an_error` in `//tools/codegen/tests:unit_tests`. |
| `SCH-012` | `read_csv_column` skips fully blank rows. | `test_fully_blank_rows_are_skipped` in `//tools/codegen/tests:unit_tests`. |
| `SCH-001` | Every schema of the bundle declares the draft 2020-12 dialect. | `//specs/schemas:schema_tests`; the dialect rule. |
| `SCH-002` | Every schema of the bundle declares an absolute, unique `$id` that matches its versioned raw URL, and the release tag of that URL matches the whole tag. | `//specs/schemas:schema_tests`; the identity and uniqueness rules; `//specs/schemas:release_tag_tests`. |
| `SCH-003` | Every object schema of the bundle is closed. | `//specs/schemas:schema_tests`; the closed-object rule. |
| `SCH-006` | Every union of the bundle uses a `type` discriminator with unique `const` values. | `//specs/schemas:schema_tests`; the discriminator rule. |
| `SCH-008` | Every relative `$ref` of the bundle resolves inside the bundle. | `//specs/schemas:schema_tests`; the reference rule. |
| `SCH-009` | The schema contract is validated against the built bundle, not against the source tree. | `//specs/schemas:schema_tests`; 6 bundle files checked, 0 violations. |
| `SCH-020` | The ten prototype defects `SCH-D01` to `SCH-D10` are closed. | `specifications/schema.md`; the bundle test reports no violation. |
| `SCH-022` | The pattern of `schemaVersion` is the one of a semantic version, and it matches the whole text. | `//specs/schemas:schema_tests`; the check of the pattern reads the pattern that `validator.schema.json` carries and rejects a leading zero, a Unicode digit, and a trailing newline or carriage return. |
| `SCH-023` | The width of an image excludes zero in the schema, and the length of a margin stays non-negative. | `//specs/schemas:schema_tests`; the width rule reads the schemas of the built bundle and checks that the width of an image excludes zero and that the shared length schema keeps its lower bound of zero. |
| `SCH-024` | Both SDKs carry the schema contract as a generated source file, validate an instance against it, report every rule that the instance breaks, and report a keyword of the contract that the validator does not implement. | `//packages/python/tests:schema_tests` and `//packages/typescript:schema_test_run`; the keyword and diagnostic cases of both SDKs, and the stage `//tests/schema:schema_py`, which walks the whole embedded contract. The embedded sources are produced by `//tools/schemagen` from the bundle of `//specs/schemas:schema_bundle`. |
| `DOC-015` | The root `README.md` uses standard code fences and LF line endings. | Documentation validation script run on 2026-11-24. |
| `DOC-016` | `.gitattributes` pins LF for text files and `.editorconfig` pins UTF-8, LF, final newline, and indentation. | Files present at the repository root. |
| `DOC-021` | `scripts/validate_docs.py` validates the documents, the requirement index, the ADR index, and the schema references with the standard library only. | `//scripts:docs_checks`; 64 files, 500 requirements, and 3 workflows checked with 0 errors. |
| `DOC-012` | The documentation gate runs on pull requests. | The `Documentation gate` job of `.github/workflows/pr.yml`. |
| `DOC-013` | The documentation gate runs on `main`. | The `Documentation gate` job of `.github/workflows/main.yml`. |
| `DOC-022` | The repository gate validates the workflow files: pinned actions, declared permissions, no write access or secret in a pull request workflow, and no `pull_request_target`. | `//scripts:docs_checks`; 3 workflows checked. |
| `DOC-023` | The repository gate validates the CODEOWNERS file: it exists, every rule names an owner, and one rule covers every path. | `//scripts:docs_checks`; the CODEOWNERS file is checked. |
| `DOC-006` | Every code fence of the documents declares a language. | `//scripts:docs_checks`; the code fence rule. |
| `BUILD-008` | Every CSV used by a template is declared in the `catalogs` attribute of the rule, and the generator rejects a placeholder whose catalog is not declared. | `//tools/codegen:typcast_codegen`; `//tools/codegen/tests:unit_tests`. |
| `REPO-006` | Every template CSV is declared in the Bazel rule, so the sandbox provides the file and the cache invalidates when it changes. | `//tools/codegen:typcast_codegen`; `//tools/codegen/tests:unit_tests`. |
| `REPO-002` | No module of `specs/` imports the SDK package, so the contract depends on no SDK code. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-003` | Each SDK depends on no code outside its own package, so the two SDKs cannot depend on each other. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-007` | The generated published schemas are committed only when every manifest, every schema source, and the changelog agree on the release version. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-008` | The Python project is named `typcast`, and the package directory `packages/python/src/typcast` holds the `__init__.py` of the import path. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-010` | No module of `scripts/` imports the SDK package, so the repository checks need no SDK installation. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-011` | Every package directory that holds Python modules holds an `__init__.py`. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-012` | The root manifest holds the exact version of the TypeScript compiler, the SDK manifest holds none, and `MODULE.bazel` reads the version from the root manifest. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `REPO-001` | Every source file belongs to a Bazel package, and no source file sits in the root package, so the build sees every file of the repository. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`; `bazel build //...`. |
| `REPO-009` | The npm manifest of the TypeScript SDK is named `typcast`, so the publication uses the reserved name. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-003` | The lock file of the Bazel module is present, is not empty, and is tracked by git. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-004` | The Python toolchain is pinned to one version in `python.defaults()` and `python.toolchain()`, and the module file names no system Python. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-005` | Every package directory that holds Python modules holds an `__init__.py`. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-009` | The generated published schemas are committed only when every manifest, every schema source, and the changelog agree on the release version. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-011` | Every test module is a complete program with an `if __name__ == "__main__":` guard, so the build needs no `--test_filter`. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-013` | The root manifest holds the exact version of the TypeScript compiler, the SDK manifest holds none, and `MODULE.bazel` reads the version from the root manifest. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-001` | Every source file belongs to a Bazel package, and no source file sits in the root package, so Bazel remains the build system of every file. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`; `bazel build //...`. |
| `BUILD-002` | `.bazelversion` holds a Bazel version, and no workflow overrides it, so every lane uses the same Bazel. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `BUILD-006` | The branch protection of `main` requires the `Build` checks of the pull request lane, and every job of that lane runs `bazel build //...`. | The branch protection settings of the repository; the checks passed on 2026-11-24. |
| `BUILD-007` | The branch protection of `main` requires the `Test` checks of the pull request lane, and every job of that lane runs `bazel test //...`. | The branch protection settings of the repository; the checks passed on 2026-11-24. |
| `DOC-014` | No module of `scripts/` imports the SDK package, so the documentation tooling adds no SDK runtime dependency. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `DOC-017` | Every ADR holds the title, the fields, and the sections of the template of `docs/decisions/README.md`, in the documented order. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `DOC-026` | The rules of the repository structure checks are covered by unit tests, and the checks run in the pull request lane, in the main lane, and in the release lane. | `//scripts/tests:repository_tests`; 54 cases; the `Repository checks` job of `pr.yml` and `main.yml`; the `verify` job of `release.yml`. |
| `DOC-027` | The repository publishes the scope document, and the root README links it. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `DOC-001` | Every document is UTF-8 without a byte order mark. | `//scripts:docs_checks`; the encoding rule. |
| `DOC-002` | Every document uses LF line endings and ends with a final newline. | `//scripts:docs_checks`; the encoding rule. |
| `DOC-003` | No document contains an emoji or a dingbat. | `//scripts:docs_checks`; the text hygiene rule. |
| `DOC-004` | No document contains a replacement character. | `//scripts:docs_checks`; the text hygiene rule. |
| `DOC-005` | No document contains a mojibake sequence. | `//scripts:docs_checks`; the text hygiene rule. |
| `DOC-007` | Every document has exactly one level-1 heading, and it is the first line of the document. | `//scripts:docs_checks`; the heading rules. |
| `DOC-008` | Every internal link of the documents resolves. | `//scripts:docs_checks`; the link rule. |
| `DOC-009` | The Mermaid diagrams parse: the flowchart has a direction and readable statements, the sequence diagram declares every participant, and every block is closed. | `//scripts:docs_checks`; the diagram rule. |
| `DOC-010` | The external links are checked with a timeout, and an unreachable link is a warning that does not block the merge. | `//scripts:check_links`; `//scripts/tests:link_tests`. |
| `DOC-024` | The external link check runs in the pull request lane and in the main lane. | The `Link check` job of `.github/workflows/pr.yml` and `main.yml`. |
| `DOC-025` | The rules of the repository gate and of the external link check are covered by unit tests, including the encoding and the text hygiene rules. | `//scripts/tests:docs_tests`; `//scripts/tests:link_tests`. |
| `TEST-016` | `//specs/schemas:schema_tests` validates every bundle file and resolves every relative `$ref`, and `//specs/schemas:release_tag_tests` covers the release tag pattern of the identity rule. | `//specs/schemas:schema_tests`; 6 bundle files checked, 0 violations; `//specs/schemas:release_tag_tests`; 4 cases. |
| `TEST-025` | The test lane runs on Windows and Linux. | The `Test` jobs of the workflows; the first run passed on `windows-latest` and `ubuntu-latest`. |
| `TEST-026` | `//tools/publish/tests:publish_tests` covers the publisher with unit tests and with an integration test against the built bundle. | `//tools/publish/tests:publish_tests`; 45 cases. |
| `TEST-027` | `//scripts/tests:version_tests` covers the release version check. | `//scripts/tests:version_tests`; 15 cases. |
| `TEST-028` | The publisher tests serve the published files from a local server, so the test suite needs no network access. | `//tools/publish/tests:publish_tests`; the `PublishedUrlTests` cases. |
| `TEST-029` | The publisher tests cover the content, the member metadata, and the byte-for-byte determinism of the schema archive. | `//tools/publish/tests:publish_tests`; the `ArchiveTests` cases. |
| `TEST-030` | The unit tests cover the rules of the repository gate and of the external link check, including the encoding and the text hygiene rules. | `//scripts/tests:docs_tests`; `//scripts/tests:link_tests`. |
| `TEST-031` | The unit tests cover the version bump, the publication, the verification, and the cleanup of the release preparation. | `//scripts/tests:release_tests`; 20 cases. |
| `TEST-032` | The rehearsal covers the release preparation end to end with the manifests, the schema sources, and the bundle of the build, so that the path of the release lane runs in the test lane. | `//scripts/tests:release_flow_tests`; 6 cases. |
| `TEST-033` | The validation fixtures are shared by both SDKs, and the validation contract runners compare the diagnostics of every negative validation fixture, in the order the engine reports them. | `//tests/contract:validation_py`; `//tests/contract:validation_ts_test`; the fixtures under `tests/fixtures/validation/` and the manifest that names the diagnostics of every negative fixture. |
| `TEST-034` | The schema fixtures are shared by both SDKs, and the schema contract runners compare the diagnostics of every negative schema fixture, in the order the validator reports them. | `//tests/contract:schema_py`; `//tests/contract:schema_ts_test`; the fixtures under `tests/fixtures/schema/` and the manifest that names the diagnostics of every negative fixture. The stage `//tests/schema:schema_py` walks the whole embedded contract and checks every valid document fixture and every canonical document of the builder. |
| `REL-012` | `//scripts:check_version` compares the version of every manifest, the contract version of every schema source, and the changelog with the tag, and the release lane runs the check on the tagged commit. | `//scripts:check_version`; `//scripts/tests:version_tests`; 15 cases. |
| `REL-032` | `//tools/publish:publish_schemas` publishes exactly the files of the bundle manifest, sets the `$id` of every file to the versioned raw URL of the release tag, and rejects a version that is not a release tag. | `//tools/publish:publish_schemas`; `publish` and `check` verified against the built bundle with an illustrative `v1.0.0` tag. |
| `REL-033` | `//scripts:check_version` compares the version of every manifest, the contract version of every schema source, and the changelog with the tag, and reports every mismatch. | `//scripts:check_version`; `//scripts/tests:version_tests`; 15 cases. |
| `REL-034` | `publish_schemas verify` fetches every published schema from its versioned raw URL and compares the served bytes with the file of the tagged commit. | `//tools/publish:publish_tests`; the `PublishedUrlTests` cases. |
| `REL-036` | `//scripts:prepare_release` sets the release version in every manifest and in every schema source, publishes the built bundle under `specs/schemas/`, verifies the version consistency, the published bundle, and the archive, and removes the generated published files from the development branch. The rehearsal runs the path with the files of the repository and the bundle of the build. | `//scripts:prepare_release`; `//scripts/tests:release_tests`; 20 cases; `//scripts/tests:release_flow_tests`; 6 cases. |
| `REL-041` | The `preflight` job of the release lane proves that the ref that triggered the lane is a tag and that the input of a manual dispatch names the same tag, before any other job runs. | `.github/workflows/release.yml`; the preflight cases of `//scripts/tests:docs_tests`. |
| `REL-042` | The identity of the release, the source of every checkout, and the concurrency lock come from the ref that triggered the lane, and the manual input names none of them. | `.github/workflows/release.yml`; the identity, the checkout, and the concurrency cases of `//scripts/tests:docs_tests`. |
| `REL-043` | The scripts of the release lane hold no context expression, and the context of the run reaches a script through the environment of its step. | `.github/workflows/release.yml`; the script case of `//scripts/tests:docs_tests`. |
| `REL-044` | Every job of the release lane waits for the preflight, and every publishing job waits for every gate of the lane. | The `needs` of the jobs of `.github/workflows/release.yml`; the graph cases of `//scripts/tests:docs_tests`. |
| `REL-045` | The `docs` job of the release lane runs the documentation gate on the tagged commit, and the `package` job waits for it. | `.github/workflows/release.yml`; the documentation gate case of `//scripts/tests:docs_tests`. |
| `REL-046` | The repository gate rejects a release workflow that breaks the rules of the release lane, and it keeps the rules that apply to the pull request workflows. | `scripts/validate_docs.py`; `//scripts/tests:docs_tests`; the release workflow cases and the pull request workflow cases of the gate. |
| `CI-001` | The repository has the pull request validation, the main integration, and the release workflows. | `.github/workflows/pr.yml`, `.github/workflows/main.yml`, and `.github/workflows/release.yml`. |
| `CI-002` | The pull request workflows have read-only permissions. | `permissions: contents: read` in `pr.yml` and `main.yml`; the repository gate rejects write access in a pull request workflow. |
| `CI-003` | No pull request workflow reads a secret. | No workflow reads a secret; the repository gate rejects a secret in a pull request workflow. |
| `CI-004` | The main integration workflow runs on every push to `main`. | `.github/workflows/main.yml`. |
| `CI-010` | The Bazel cache is separated by operating system. | The cache key of the workflows holds the operating system and the architecture. |
| `CI-011` | The cache key holds the Bazel version, the lockfile, and the build files. | The cache configuration of the workflows hashes `.bazelversion`, `MODULE.bazel.lock`, and the build files. |
| `CI-012` | The build and the test lane run on Windows and Linux. | The workflows; the first run passed on `windows-latest` and `ubuntu-latest`. |
| `CI-014` | The documentation gate runs on pull requests and on `main`. | The `Documentation gate` job of `pr.yml` and `main.yml`. |
| `CI-017` | The release workflow uses one concurrency group per ref that triggered it and does not cancel a run. | `.github/workflows/release.yml`. |
| `CI-019` | Every action is pinned to a commit SHA. | The three workflow files; the repository gate rejects a tag or a branch. |
| `CI-020` | Only the release lane publishes, and it has no trigger for a pull request. | The three workflow files; the pull request workflow has read-only permissions. |
| `CI-006` | The release lane verifies the version consistency before it publishes. | The `verify` job of `.github/workflows/release.yml`, and the `needs` of the publishing jobs. |
| `CI-007` | The release lane builds the artifacts from the tagged commit. | Every job of `.github/workflows/release.yml` checks out the tagged commit, and the `package` job builds the artifacts from it. |
| `CI-008` | The release lane runs the install tests before it publishes. | The `install` job of `.github/workflows/release.yml`, and the `needs` of the publishing jobs. |
| `CI-009` | The publication uses the identity token of the workflow or a token of the environment, and never a secret of the repository. | The `publish-pypi` and `publish-npm` jobs of `.github/workflows/release.yml`. |
| `CI-016` | The release attaches the checksums and the bill of materials. | The `package` job writes `SHA256SUMS` and the bill of materials, and the `release` job attaches them. |
| `CI-021` | The test lane prints the output of every failing test. | `test --test_output=errors` in `.bazelrc`. |
| `CI-025` | The workflow files are in their own commits. | The commits `ci: add the pull request validation workflow`, `ci: add the main integration workflow`, and `ci: add the release verification workflow`. |
| `CI-027` | The pull request and main lanes run the build, the test lane, the clean checkout build, the documentation gate, the repository structure checks, and the external link check, and the release lane proves the identity of the release, verifies the version, the tagged build, the published bundle, the archive of the published bundle, the documentation, and the raw URLs. | The three workflow files; the first pull request run passed on 2026-11-24. |
| `CI-015` | The pull request lane reviews the dependencies of the pull request, and the secret scanning and the push protection are enabled in the settings of the repository. | The `Dependency review` job of `pr.yml`; `security_and_analysis` of the repository API. |
| `CI-029` | The pull request lane reviews the dependencies of the pull request with an action that is pinned to a commit SHA. | The `Dependency review` job of `pr.yml`; `actions/dependency-review-action` is pinned to a commit SHA. |
| `CI-026` | The release lane verifies the published schema bundle, the archive of the published bundle, and the versioned raw URLs. | `//scripts/tests:release_flow_tests`; the rehearsal of the release path. |
| `CI-028` | The repository gate rejects an unpinned action, a workflow without permissions, write access or a secret in a pull request workflow, and `pull_request_target`. | `scripts/validate_docs.py`; `//scripts:docs_checks`; 3 workflows checked. |
| `CI-030` | The `preflight` job of the release lane compares the type of the ref with `tag` before any other job runs, and the repository gate rejects a release workflow whose preflight does not. | `.github/workflows/release.yml`; the `preflight` case of `//scripts/tests:docs_tests`. |
| `CI-031` | The `preflight` job compares the input of a manual dispatch with the name of the ref, and the repository gate rejects a release workflow whose preflight does not. | `.github/workflows/release.yml`; the dispatch input cases of `//scripts/tests:docs_tests`. |
| `CI-032` | `RELEASE_TAG` is the name of the ref, every checkout of the release lane reads the ref, and the manual input names neither of them. | `.github/workflows/release.yml`; the identity and the checkout cases of `//scripts/tests:docs_tests`. |
| `CI-033` | The scripts of the release lane read the context of the run through the environment of their step, and the repository gate rejects a release workflow with a context expression in a script. | `.github/workflows/release.yml`; the script case of `//scripts/tests:docs_tests`. |
| `CI-034` | Every job of the release lane waits for the preflight, and every publishing job waits for every gate. | The `needs` of the jobs of `.github/workflows/release.yml`; the graph cases of `//scripts/tests:docs_tests`. |
| `CI-035` | The repository gate checks the contract of the release workflow and keeps the rules of the pull request workflows. | `scripts/validate_docs.py`; `//scripts/tests:docs_tests`; the release workflow cases and the pull request workflow cases of the gate. |
| `CI-036` | The `docs` job of the release lane runs `bazel test //scripts:docs_checks`, the `package` job waits for it, and the repository gate rejects a release lane without the gate. | `.github/workflows/release.yml`; the documentation gate case of `//scripts/tests:docs_tests`. |
| `SEC-002` | The Apache-2.0 license text is present at the repository root. | `LICENSE`, compared byte for byte with the canonical Apache-2.0 text. |
| `SEC-003` | The vulnerability reporting policy is present at the repository root and names a private channel, and it sends no reporter to a public issue. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `SEC-004` | The settings of the repository report secret scanning and push protection as enabled. | The settings of the repository; `security_and_analysis` of the repository API. |
| `SEC-005` | The ignore file holds the `.env` and `.env.*` patterns, so an environment file is never committed. | `//scripts:repository_checks`; `//scripts/tests:repository_tests`. |
| `SEC-007` | The settings of the repository enable the security updates of Dependabot, and `.github/dependabot.yml` covers the module file of Bazel, the root npm manifest, the npm manifest of the TypeScript SDK, and the Python manifest of the Python SDK. | The settings of the repository; `.github/dependabot.yml`; `//scripts:repository_checks`. |
| `SEC-026` | The `preflight` job of the release lane proves that the ref that triggered the lane is a tag and that the input of a manual dispatch names the same tag, before any other job runs. | `.github/workflows/release.yml`; the preflight cases of `//scripts/tests:docs_tests`. |
| `SEC-027` | The identity of the release, the source of every checkout, and the concurrency lock come from the ref that triggered the lane, and the scripts of the lane hold no context expression. | `.github/workflows/release.yml`; the identity, the checkout, the concurrency, and the script cases of `//scripts/tests:docs_tests`. |
| `SEC-028` | Every job of the release lane waits for the preflight, and every publishing job waits for every gate and uses the protected environment `release`. | The `needs` and the `environment` of the jobs of `.github/workflows/release.yml`; the graph cases of `//scripts/tests:docs_tests`. |
| `GOV-019` | Contributions are accepted under Apache-2.0. | `LICENSE`. |
| `GOV-006` | The repository has exactly one pull request template at `.github/PULL_REQUEST_TEMPLATE.md`, with the summary, classification, scope, requirement traceability, architecture and API impact, testing and verification, documentation, compatibility and release impact, security, final checklist, and reviewer notes sections. | `.github/PULL_REQUEST_TEMPLATE.md`. |
| `GOV-021` | The template records the commands that were run and their results, and states that an inapplicable section or checkbox is removed or marked "Not applicable". | `.github/PULL_REQUEST_TEMPLATE.md`. |
| `GOV-018` | `CODE_OF_CONDUCT.md` carries the Contributor Covenant 2.1 text and names the maintainer contact for reports. | `CODE_OF_CONDUCT.md` at the repository root. |
| `GOV-003` | The branch protection of `main` requires one approving review. | The branch protection settings of the repository. |
| `GOV-004` | The branch protection of `main` requires the eight checks of the pull request lane. | The branch protection settings of the repository; the checks passed on 2026-11-24. |
| `GOV-013` | Direct pushes to `main` are blocked; an administrator may merge a pull request without a second reviewer while the project has one maintainer. | The branch protection settings of the repository. |

| `IR-001` | The reader of both SDKs rejects a document that misses `schemaVersion`, `metadata`, `page`, or `contents`. | `//packages/python/tests:model_tests`; the missing-required-field case. |
| `IR-002` | The reader of both SDKs rejects an unknown field of the `page` object. | `//packages/python/tests:model_tests`; the unknown-node-field case. |
| `IR-003` | The constructor of both SDKs rejects empty contents, and the reader rejects a block without a supported discriminator. | `//packages/python/tests:model_tests`; the empty-contents case and the unknown-discriminator case. |
| `IR-004` | The reader of both SDKs rejects an unknown discriminator with `TYPCAST-VAL-0003`. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the negative fixture `unknown-discriminator.json`. |
| `IR-005` | The constructor of both SDKs rejects a heading level outside 1 to 6 with `TYPCAST-VAL-0005`. | `//packages/python/tests:model_tests`; the heading-level case. |
| `IR-007` | The constructor of both SDKs rejects another table alignment with `TYPCAST-VAL-0003`. | `//packages/python/tests:model_tests`; the alignment case. |
| `IR-008` | The constructor of both SDKs rejects another length unit with `TYPCAST-VAL-0004`. | `//packages/python/tests:model_tests`; the unit case. |
| `IR-011` | The constructor of both SDKs rejects an empty raw value with `TYPCAST-VAL-0006`. | `//packages/python/tests:model_tests`; the empty-raw-value case. |
| `IR-012` | The reader of both SDKs rejects a malformed version with `TYPCAST-IR-0002` and accepts a supported patch version. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the negative fixtures `malformed-version.json`, `version-leading-zero.json`, and `unsupported-version.json`, and the fixture `patch-version.json`. |
| `IR-013` | Both SDKs write every shared fixture back byte for byte in the canonical form. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the valid fixtures of the manifest. |
| `IR-014` | Both SDKs reject every negative fixture with the diagnostic code that the manifest names. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the negative fixtures of the manifest. |
| `IR-015` | The reader and the writer of both SDKs preserve the document. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the round-trip cases. |
| `IR-017` | The SDKs depend on no Typst compiler, and the model and the contract tests run without a Typst installation. | `//packages/python/tests:model_tests`; `//tests/contract:contract_py`; `//tests/contract:contract_ts_test`. |
| `IR-018` | The shared fixtures are language-neutral JSON, and both SDKs read them. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the fixtures under `tests/fixtures/documents/`. |
| `IR-021` | Both SDKs hold the numbers of a document in the binary64 number domain of ECMAScript, so a value that the domain cannot hold is narrowed the same way and a value that overflows the domain is rejected. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the number-domain cases, among them the case of an integer that overflows the domain and keeps its sign, and the fixture `large-number.json`. |
| `IR-022` | Both SDKs reject an image whose width is zero, because the IR requires a positive width, and the schema states the same rule. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the image-width cases, the fixture `invalid-image-width.json`, and `//specs/schemas:schema_tests`; the width rule. |
| `IR-023` | Both SDKs reject a JSON object that holds a key that is not a string. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the nested-key cases, and the fixture `non-string-key.json` of `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`. |
| `IR-024` | Both SDKs reject a document that holds a character that UTF-8 cannot encode when they write it. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the encodability cases, and the fixture `unpaired-surrogate.json` of `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`. |
| `IR-006` | Both SDKs report every table row whose cell count differs from the column count of its table, with `TYPCAST-VAL-0007`. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the table-shape cases of both SDKs, and the fixtures `table-row-short.json` and `table-row-long.json` of `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`. |
| `IR-010` | Both SDKs report every module alias that a module of the document uses already, with `TYPCAST-VAL-0008`. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the module-alias cases of both SDKs, and the fixture `module-alias-duplicate.json` of `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`. |
| `IR-019` | Both SDKs limit every raw node to 1 MiB by default, count the bytes of the UTF-8 encoding of the value, and accept another limit through the configuration of the call. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the raw-size cases of both SDKs, and the fixtures `raw-at-limit.json`, `raw-block-over-limit.json`, and `raw-span-over-limit.json` of `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`. |
| `API-004` | The constructors of both SDKs check the type, the enum literal, the range, and the emptiness of their arguments. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the constructor cases, including the text-length cases of the title and the author, and the negative fixture `invalid-title-length.json`. |
| `API-001` | Both SDKs expose the fluent builder with its span helpers and its table helpers, and both package roots export them. | `//packages/python/tests:builder_tests`; `//packages/typescript:builder_test_run`; the surface cases of both SDKs, and the builder cases of `//tests/contract:builder_py` and `//tests/contract:builder_ts_test`. |
| `API-002` | Every mutating method of the builder of both SDKs returns the builder itself. | `//packages/python/tests:builder_tests`; `//packages/typescript:builder_test_run`; the chaining cases of both SDKs. |
| `API-003` | The document that `build()` returns of both SDKs is an immutable snapshot that a later call of the builder does not change, and a caller cannot change it with a collection that the caller keeps. | `//packages/python/tests:builder_tests`; `//packages/typescript:builder_test_run`; the snapshot cases of both SDKs. |
| `API-005` | Both SDKs normalize a string that is passed as content to a text span, keep a span as it is, and never merge two strings. | `//packages/python/tests:builder_tests`; `//packages/typescript:builder_test_run`; the normalization cases of both SDKs, and the fixtures of `//tests/contract:builder_py` and `//tests/contract:builder_ts_test`. |
| `API-006` | The builder of both SDKs raises `ValidationError` with every error diagnostic of the document when the validation engine reports an error. | `//packages/python/tests:builder_tests`; `//packages/typescript:builder_test_run`; the negative cases of both SDKs, and the fixtures of `//tests/contract:builder_py` and `//tests/contract:builder_ts_test`. |
| `API-024` | The builder of both SDKs is documented as mutable, single-document, and not thread-safe. | The builder sections of `docs/specifications/sdk-api.md`; `//packages/python/tests:builder_tests` and `//packages/typescript:builder_test_run`; the snapshot cases of both SDKs. |
| `API-009` | Both SDKs write the canonical JSON form: two-space indentation, the field order of the contract, and a trailing newline. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; every shared fixture is written back byte for byte. |
| `API-010` | Both SDKs reject an unknown field, a missing required field, and an unsupported version. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the negative fixtures of the manifest. |
| `API-011` | The round trip of both SDKs preserves the document. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the round-trip cases. |
| `API-015` | Every error of both SDKs inherits from `TypcastError` and exposes a diagnostic. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the error cases. |
| `API-016` | Both SDKs expose the same diagnostic fields, and the contract runners compare the code of every negative fixture. | `typcast.diagnostics`; `packages/typescript/src/diagnostics.ts`; `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`. |
| `API-018` | Both package roots export the public API. | `//packages/python/tests:model_tests` imports every public type from `typcast`; `//packages/typescript:model_test_run` imports every public type from the package root. |
| `API-026` | Both package roots export the version of the package, and every export matches the manifest of its package. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the version cases, and `//scripts:repository_checks`. |
| `API-007` | The validation engine of both SDKs returns the diagnostics of the semantic rules and raises no error for a semantic problem. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the validation cases of both SDKs, and the fixtures of `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`. |
| `API-027` | Both SDKs take the configuration of the validation engine per call, hold the raw size limit only, and raise `ConfigError` with `TYPCAST-CONFIG-0004` for a limit that is not an integer that is finite and not negative. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the configuration cases of both SDKs. |
| `API-028` | The builder of both SDKs takes the validation configuration per call, applies the raw size limit of the call to the validation run of the build, and stores no configuration in the document; an argument that is not a configuration raises `ApiUsageError` with `TYPCAST-API-0001` and the path `/build`. | `//packages/python/tests:builder_tests`; `//packages/typescript:builder_test_run`; the configuration cases of both SDKs, and the scenarios `raw-at-limit` and `raw-over-limit` of `//tests/contract:builder_py` and `//tests/contract:builder_ts_test`. |
| `API-029` | Both SDKs expose `validate_schema(value)` and `validateSchema(value)` and the method `Document.validate_schema()` and `Document.validateSchema()`, report every rule that the value breaks without raising, and keep the check separate from the reader and from the semantic engine. | `//packages/python/tests:schema_tests`; `//packages/typescript:schema_test_run`; the cases of both SDKs, and the fixtures of `//tests/contract:schema_py` and `//tests/contract:schema_ts_test`. |
| `API-017` | Both SDKs write the same bytes for the same document, because both compare their output with the same golden file. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`; the golden files under `tests/fixtures/expected/`. |
| `API-030` | Both SDKs expose `to_typst(config=None)` and `toTypst(options?)` on the document, return the Typst source as a string, validate the document again before the emission, raise `ValidationError` on error diagnostics, and store no configuration in the document. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the cases of both SDKs, and the runners `//tests/contract:typst_py` and `//tests/contract:typst_ts_test`. |
| `EMIT-001` | Both emitters write UTF-8 without a byte order mark and with LF line endings. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`; the byte checks of both runners. |
| `EMIT-002` | Both emitters write the same source when they emit the same document twice. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`; the determinism case of both runners. |
| `EMIT-003` | Both emitters write the fixed header at the start of the output. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`; the header case of both runners. |
| `EMIT-004` | The golden files hold no timestamp and no random value. | The golden files under `tests/fixtures/expected/`. |
| `EMIT-005` | Both emitters write the page setup before the content. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the page-setup cases of both SDKs. |
| `EMIT-006` | Both emitters map portrait to `flipped: false` and landscape to `flipped: true`. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the orientation cases of both SDKs. |
| `EMIT-007` | Both emitters write the author and the date only when the document holds them. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the metadata cases of both SDKs. |
| `EMIT-008` | Both emitters write the module imports before the page setup. | The golden files under `tests/fixtures/expected/`; the module cases of the emitter tests of both SDKs. |
| `EMIT-009` | Both emitters write the blocks in the order of the document. | The golden files under `tests/fixtures/expected/`. |
| `EMIT-010` | Both emitters write the spans of a block in the order of the block. | The golden files under `tests/fixtures/expected/`. |
| `EMIT-011` | Both emitters escape every character of the table of the node catalog in a text span. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the escaping cases of both SDKs, and the golden file `escaping.typ`. |
| `EMIT-012` | Both emitters write a raw value and a raw span verbatim. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the raw cases of both SDKs, and the golden file `full.typ`. |
| `EMIT-013` | Both emitters write the header of a table with `table.header`. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the table case of both SDKs, and the golden file `full.typ`. |
| `EMIT-014` | Both emitters write the alternative text of an image. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the image case of both SDKs, and the golden file `full.typ`. |
| `EMIT-015` | Both emitters write the caption of an image inside a figure. | The golden file `full.typ`. |
| `EMIT-016` | Both emitters write a page break as `#pagebreak()`. | The golden file `full.typ`. |
| `EMIT-017` | Both emitters write an asset path with the separator `/`. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the path case of both SDKs. |
| `EMIT-018` | Both emitters reject a node of an unknown type with `TYPCAST-EMIT-0002`. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the unknown-type case of both SDKs. |
| `EMIT-019` | Both emitters raise instead of returning partial output. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the negative cases of both SDKs. |
| `EMIT-020` | The emitter of each SDK imports no file system API and no process API. | `typcast/emitter/emitter.py`; `packages/typescript/src/emitter/emitter.ts`. |
| `EMIT-021` | Both emitters end the output with exactly one newline. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`; the newline case of both runners. |
| `EMIT-022` | Both emitters write the same bytes for the same document, because both compare their output with the same golden file. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`. |
| `EMIT-023` | Both emitters write a monospace span as the raw text of Typst and reject a value that the raw text cannot hold with `TYPCAST-EMIT-0003`. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the monospace cases of both SDKs. |
| `EMIT-024` | Both emitters escape a list marker at the start of a line when the marker could open a list. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the list-marker cases of both SDKs, and the golden file `list-marker.typ`. |
| `DIAG-001` | Both SDKs expose the documented diagnostic shape. | `typcast.diagnostics`; `packages/typescript/src/diagnostics.ts`; the diagnostic cases of the model tests. |
| `DIAG-004` | Both SDKs expose the same diagnostic fields, and the contract runners compare the code of every negative fixture. | `typcast.diagnostics`; `packages/typescript/src/diagnostics.ts`; `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`. |
| `DIAG-005` | `ValidationError` and `SerializationError` of both SDKs inherit from `TypcastError`. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the error cases. |
| `DIAG-006` | The diagnostic of a rejected document carries the JSON Pointer of the failing node. | `//packages/python/tests:model_tests`; the diagnostic-path case. |
| `DIAG-013` | Both SDKs escape the tokens of a JSON Pointer, so a property named `bad/name` is reported as `/bad~1name`. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the escaped-pointer cases. |
| `DIAG-014` | The details of a diagnostic of both SDKs stay JSON-serializable, even when the rejected value has a type that JSON cannot represent. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the details cases. |
| `DIAG-015` | Both SDKs report an invalid input with the same message, and the message shows at most 64 code points of a rejected value. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the message cases, and `//tests/contract:contract_py` and `//tests/contract:contract_ts_test` compare the message of every negative fixture that the manifest names. |
| `DIAG-016` | Both SDKs describe an invalid input with the same details, except the reason of the parser of the runtime. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the details cases, and `//tests/contract:contract_py` and `//tests/contract:contract_ts_test` compare the details of every negative fixture that the manifest names. |
| `DIAG-017` | Both SDKs show a rejected value in one canonical form, with the same escaping and the same limit of 64 Unicode code points. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the rejected-value cases, and the fixtures of the manifest that hold a quoted, a control-character, or a long value. |
| `DIAG-018` | The validation engine of both SDKs reports every problem it finds and reports the diagnostics in the order of the document. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the order cases of both SDKs, and the fixture `multiple-problems.json` of `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`. |
| `DIAG-019` | Both SDKs report the violations of the schema contract with the family `TYPCAST-SCH-*` and the phase `validation`, name the keyword of the broken rule in the details, and report the same diagnostics in the same order. | `//packages/python/tests:schema_tests`; `//packages/typescript:schema_test_run`; the diagnostic cases of both SDKs, and the fixtures of `//tests/contract:schema_py` and `//tests/contract:schema_ts_test`. |
| `DIAG-020` | Both SDKs report the failures of the emitter with the family `TYPCAST-EMIT-*` and the phase `emit`, name the node that they cannot emit in the path and in the details, and report the same diagnostic. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the diagnostic cases of both SDKs. |
| `DIAG-009` | Every diagnostic message of both SDKs is English. | `typcast.diagnostics`; `packages/typescript/src/diagnostics.ts`. |
| `DIAG-010` | An application handles an error by its code, and the manifest names the expected code of every negative fixture. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the manifest of the shared fixtures. |
| `NODE-001` | The model of both SDKs holds the seven block types of the catalog and no other. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the node-type case. |
| `NODE-002` | The model of both SDKs holds the seven inline span types of the catalog and no other. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the node-type case. |
| `NODE-003` | The constructor of both SDKs rejects a heading level outside 1 to 6. | `//packages/python/tests:model_tests`; the heading-level case. |
| `NODE-004` | The constructor of both SDKs rejects empty heading and paragraph content. | `//packages/python/tests:model_tests`; the empty-content case. |
| `NODE-010` | The constructor of both SDKs requires a non-empty alternative text of an image. | `//packages/python/tests:model_tests`; the image cases. |
| `NODE-011` | The model of both SDKs holds an optional caption, and the canonical JSON omits the field when it is absent. | `//packages/python/tests:model_tests`; the optional-field case. |
| `NODE-008` | Both SDKs report every table row whose cell count differs from the column count of its table. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the table-shape cases of both SDKs, and the fixtures `table-row-short.json` and `table-row-long.json` of `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`. |
| `NODE-023` | Both SDKs enforce the raw size limit at `build()` and again before the emission, and report it with `TYPCAST-VAL-0010`. | `//packages/python/tests:validation_tests`; `//packages/typescript:validation_test_run`; the raw-size cases of both SDKs, and the raw cases of `//packages/python/tests:builder_tests` and `//packages/typescript:builder_test_run`, which build a raw node at the limit and one over the limit. The check before the emission is covered by `//packages/python/tests:emitter_tests` and `//packages/typescript:emitter_test_run`, which emit a raw node at the limit and one over the limit. |
| `NODE-005` | The model of both SDKs holds the `ordered` flag of a list, and both emitters write `-` and `+` for the two kinds. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the list cases of both SDKs. |
| `NODE-007` | The model of both SDKs holds the header and the alignment of a column, and both emitters write `table.header` and the alignment. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the table case of both SDKs. |
| `NODE-013` | Both emitters write a page break as `#pagebreak()`. | The golden file `tests/fixtures/expected/full.typ`. |
| `NODE-014` | Both emitters write a raw value and a raw span verbatim. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the raw cases of both SDKs, and the golden file `full.typ`. |
| `NODE-015` | Both emitters write a raw value and a raw span without escaping them and without parsing them. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the raw cases of both SDKs, and the golden file `full.typ`. |
| `NODE-016` | Both emitters escape every character of the table of the node catalog in a text span. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the escaping cases of both SDKs, and the golden file `tests/fixtures/expected/escaping.typ`. |
| `NODE-017` | Both emitters write a nested emphasis recursively. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the nested-emphasis case of both SDKs. |
| `NODE-018` | Both emitters write the display text and the target of a link. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the link case of both SDKs, and the golden file `full.typ`. |
| `NODE-019` | Both emitters write a line break as `#linebreak()`. | The golden file `tests/fixtures/expected/full.typ`. |
| `NODE-020` | Both emitters reject a node of an unknown type with `TYPCAST-EMIT-0002`. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the unknown-type case of both SDKs. |
| `NODE-021` | Both emitters write the blocks in the order of the document. | The golden files under `tests/fixtures/expected/`. |
| `NODE-022` | Both emitters write the spans of a block in the order of the block. | The golden files under `tests/fixtures/expected/`. |
| `TEST-035` | Every valid document fixture has a golden Typst file, and both SDKs compare their output with that file. | `//tests/contract:typst_py`; `//tests/contract:typst_ts_test`; the golden files under `tests/fixtures/expected/`. |
| `ASSET-001` | Both SDKs take the asset root per call, resolve it to an absolute real path, and report a root that is missing, that is not a directory, or that the process cannot read with `TYPCAST-CONFIG-0001`. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the root cases of both SDKs. |
| `ASSET-002` | Both SDKs normalize the separator of Windows to `/` and reject a path that is not relative. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the path cases of both SDKs, and the fixtures `windows-separator`, `absolute-path`, and `windows-path` of the asset contract runners. |
| `ASSET-003` | Both SDKs reject an absolute path, a drive letter, a UNC prefix, a URI, and a data URI before they read a file. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the path cases of both SDKs, and the fixtures `absolute-path`, `windows-path`, and `remote-path` of the asset contract runners. |
| `ASSET-004` | Both SDKs reject an empty segment, a `.` segment, and a `..` segment. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the path cases of both SDKs, and the fixtures `traversal-path`, `dot-segment`, and `empty-segment` of the asset contract runners. |
| `ASSET-005` | Both SDKs resolve the real path of every file and reject a file that stays outside the root. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the link cases of both SDKs. |
| `ASSET-006` | Both SDKs follow the symbolic links, accept a link that stays inside the root, and reject a link that points outside it. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the link cases of both SDKs. |
| `ASSET-007` | Both SDKs reject a directory and another file that is not a regular file. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the directory case of both SDKs, and the fixture `directory-image` of the asset contract runners. |
| `ASSET-008` | Both SDKs report a file that does not exist with `TYPCAST-IO-0001`. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the missing-file case of both SDKs, and the fixture `missing-image` of the asset contract runners. |
| `ASSET-009` | The model of both SDKs rejects an alias that is not an identifier, and the validation engine of both SDKs reports an alias that the document uses twice. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the module cases of both SDKs, and the duplicated-alias case of `//packages/python/tests:validation_tests` and `//packages/typescript:validation_test_run`. |
| `ASSET-010` | The model of both SDKs rejects a module that names an alias and items at the same time. | `//packages/python/tests:model_tests`; `//packages/typescript:model_test_run`; the module cases of both SDKs. |
| `ASSET-011` | Both emitters write the module imports in the order of the document. | `//packages/python/tests:emitter_tests`; `//packages/typescript:emitter_test_run`; the module cases of both SDKs, and the golden files under `tests/fixtures/expected/`. |
| `ASSET-012` | The staging of both SDKs copies every file of the plan to the path that mirrors its relative path. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the staging cases of both SDKs. |
| `ASSET-013` | Both SDKs resolve a path that two nodes name once, and the staging copies it once. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the duplicate case of both SDKs, and the fixture `duplicate-path` of the asset contract runners. |
| `ASSET-014` | Both SDKs report two files that normalize to the same destination with `TYPCAST-IO-0004` and the reason `conflict`. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the conflict case of both SDKs. |
| `ASSET-016` | The staging of both SDKs copies the referenced files only, and the workspace holds no other file. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the staging cases of both SDKs. |
| `ASSET-017` | Both SDKs enforce the limit of the path, of the image, of the module, and of the whole document, and the limits table of the assets document names the four values. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the limit cases of both SDKs. |
| `ASSET-018` | Both SDKs reject a remote path, and the layer opens no socket. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the path cases of both SDKs, and the fixture `remote-path` of the asset contract runners. |
| `ASSET-020` | The layer of both SDKs imports no network API, and the tests of the layer run without a network. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`. |
| `API-031` | Both SDKs expose `resolve_assets()` and `resolveAssets()` and `stage_assets()` and `stageAssets()`, take the root per call, store no root in the document, and copy the referenced files into a workspace that mirrors their relative paths. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the cases of both SDKs, and the runners `//tests/contract:assets_py` and `//tests/contract:assets_ts_test`. |
| `DIAG-021` | Both SDKs report the failures of the asset layer with the family `TYPCAST-IO-*` and the phase `io`, and the contract runners compare the code, the path, the message, and the details of every fixture. | `//packages/python/tests:asset_tests`; `//packages/typescript:asset_test_run`; the diagnostic cases of both SDKs, and the fixtures of `//tests/contract:assets_py` and `//tests/contract:assets_ts_test`. |
| `TEST-036` | The asset fixtures are shared by both SDKs, and the asset contract runners compare the resolution and the diagnostics of every fixture. | `//tests/contract:assets_py`; `//tests/contract:assets_ts_test`; the fixtures under `tests/fixtures/assets/` and the manifest that names the cases. |
| `REPO-004` | Both contract runners check the schema version of the fixtures against the version of their own SDK. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the contract-version case. |
| `REPO-005` | The fixtures under `tests/fixtures/documents/` are language-neutral JSON, and both contract runners read them. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`. |
| `TEST-002` | The fixtures under `tests/fixtures/documents/` are language-neutral JSON. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`. |
| `TEST-017` | Both contract runners read every valid fixture, write it back byte for byte, and read it again. | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the round-trip cases. |
| `TEST-018` | The shared fixtures cover the seven block types and the seven inline span types, and the model tests serialize every type. | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run`; the node-type case. |
| `COMP-001` | Both adapters invoke the Typst CLI, which is the only backend of the MVP. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the command cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| `COMP-002` | Both adapters use the explicit path of the configuration when it is set, and the `typst` executable of the `PATH` otherwise. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the discovery cases of both SDKs. |
| `COMP-003` | Neither SDK bundles nor installs Typst, and the manifests of the packages carry no dependency on it. | `packages/python/src/typcast/compiler/` and `packages/typescript/src/compiler/` hold no download and no installer; `//scripts:repository_checks`; the dependency direction check. |
| `COMP-004` | Both adapters query the version of the compiler before the compilation. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the version cases of both SDKs. |
| `COMP-005` | Both adapters reject a version outside the supported range, and the flag `allow_unsupported_typst` turns the rejection into a warning. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the unsupported-version cases of both SDKs, and the fixtures `unsupported_version` and `unsupported_version_allowed` of the manifest under `tests/fixtures/compiler/`. |
| `COMP-006` | Both adapters invoke the compiler without a shell, with the arguments as an array. | `packages/python/src/typcast/compiler/process.py` and `packages/typescript/src/compiler/process.ts`; the command cases of both SDKs. |
| `COMP-007` | Both adapters set `--root` to the workspace of the compilation. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the command cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| `COMP-008` | Both adapters pass `--diagnostic-format short` to the compiler. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the command cases of both SDKs. |
| `COMP-009` | Both adapters apply the timeout of the call to the compilation. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the timeout cases of both SDKs. |
| `COMP-010` | Both adapters terminate the compiler when the timeout expires. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the timeout cases of both SDKs. |
| `COMP-011` | Both adapters report a non-zero exit with `TYPCAST-COMPILER-0004`. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the failure cases of both SDKs, and the fixtures `failed_compilation` and `raw_failure` of the manifest under `tests/fixtures/compiler/`. |
| `COMP-012` | Both adapters report a missing or invalid output with `TYPCAST-COMPILER-0005`. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the output cases of both SDKs, and the fixture `invalid_output` of the manifest under `tests/fixtures/compiler/`. |
| `COMP-013` | Both adapters check the header of the output before they return it. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the output cases of both SDKs. |
| `COMP-014` | Both adapters copy the assets of the document into the workspace. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the asset cases of both SDKs, and the fixture `assets` of the manifest under `tests/fixtures/compiler/`. |
| `COMP-015` | Both adapters remove the workspace after the compilation, whether it succeeded or failed. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the workspace cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| `COMP-016` | Both adapters write the output through a temporary file in the directory of the destination and rename it into place. | `packages/python/src/typcast/compiler/adapter.py` and `packages/typescript/src/compiler/adapter.ts`; the output cases of both SDKs. |
| `COMP-017` | Both adapters leave no partial output at the requested path when the compilation fails. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the failure cases of both SDKs. |
| `COMP-018` | Both adapters record the version that the compiler reported in the result. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the result cases of both SDKs. |
| `COMP-019` | Both adapters parse the short output of the compiler into the location of the diagnostic. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs, and the fixture `failed_compilation` of the manifest under `tests/fixtures/compiler/`. |
| `COMP-020` | Both adapters keep the raw output of the compiler in the details of the diagnostic. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs. |
| `COMP-021` | Both adapters point the package cache at the workspace and open no socket. | The command cases of both SDKs, and the file `packages/python/src/typcast/compiler/process.py` and `packages/typescript/src/compiler/process.ts`, which import no network API. |
| `COMP-022` | Neither adapter retries a failed compilation. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the failure cases of both SDKs, which count one invocation of the compiler. |
| `API-008` | Both adapters validate the document again before the compilation, and raise `ValidationError` on error diagnostics. | `//packages/python/tests:emitter_tests` and `//packages/typescript:emitter_test_run`; the validation cases of both SDKs, and `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the validation case of both SDKs. |
| `API-012` | Both adapters return a `CompileResult` with the PDF, the path, the diagnostics, the compiler version, and the duration. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the result cases of both SDKs. |
| `API-013` | Both adapters return the bytes of the PDF when no path is named, and write the PDF when a path is named. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the output cases of both SDKs. |
| `API-014` | Both adapters write the PDF atomically and leave no partial output on failure. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the output and failure cases of both SDKs. |
| `API-023` | Both adapters require the asset root only for a compilation that needs assets. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the asset cases of both SDKs, and the fixtures `assets` and `missing_asset_root` of the manifest under `tests/fixtures/compiler/`. |
| `API-032` | Both package roots expose `compile_pdf()` and `write_pdf()` and `compilePdf()` and `writePdf()`, take the compiler path, the asset root, the timeout, and the flag that allows an unsupported version per call, store no configuration in the document, validate the document again, and raise `CompileError` for a failure of the compiler. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| `DIAG-007` | Both adapters keep the raw output of the compiler in `details.raw`. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs, and the fixtures `failed_compilation` and `raw_failure` of the manifest under `tests/fixtures/compiler/`. |
| `DIAG-008` | Both adapters report the file, the line, and the column of a diagnostic of the compiler that it can parse. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs, and the fixture `failed_compilation` of the manifest under `tests/fixtures/compiler/`. |
| `DIAG-022` | Both adapters report the failures of the compiler with the family `TYPCAST-COMPILER-*` and the phase `compiler`, and the contract runners compare the code, the path, the severity, the message, and the location of every fixture. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the diagnostic cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| `TEST-021` | The tests cover the timeout of the compilation and the compiler that was not found. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the timeout and missing-compiler cases of both SDKs, and the fixtures `timeout` and `missing_compiler` of the manifest under `tests/fixtures/compiler/`. |
| `TEST-022` | The tests cover the cleanup of a partial output. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the output and failure cases of both SDKs. |
| `TEST-037` | The compiler fixtures are shared by both SDKs, and the compiler contract runners compare the command, the workspace, and the diagnostics of every fixture. | `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`; the fixtures under `tests/fixtures/compiler/`, the manifest that names the cases, and the fake compiler under `tests/compiler/`. |
| `ASSET-015` | Both adapters remove the workspace of a compilation, so no asset of a compilation stays behind. | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the workspace cases of both SDKs, and the runners `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| `REL-005` | The build produces the wheel and the source distribution of the Python SDK. | `//packages/python:wheel` and `//packages/python:sdist`; the archive cases of `//tools/packaging/tests:packaging_tests`. |
| `REL-006` | The build produces the npm package of the TypeScript SDK. | `//packages/typescript:npm_package`; the package cases of `//tools/packaging/tests:packaging_tests`. |
| `REL-008` | The builder writes the checksums of every artifact in the format of the `sha256sum` tool. | `//tools/packaging:build_package checksums`; the checksum case of `//tools/packaging/tests:packaging_tests`. |
| `REL-009` | The builder writes the bill of materials of the release. | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`. |
| `REL-010` | Every artifact carries the license of the repository, and the repository gate rejects a copy that differs. | `//scripts:repository_checks`; the license cases of `//scripts/tests:repository_tests`, and the license checks of the install tests. |
| `REL-013` | The release lane runs the install tests before the publishing jobs, and the publishing jobs need that job. | The `install` job of `.github/workflows/release.yml`, and the `needs` of the publishing jobs. |
| `REL-014` | The publication to PyPI uses the trusted publishing of the registry with the identity token of the workflow, and the publication to npm uses the token of the environment with the provenance of the registry. | The `publish-pypi` and `publish-npm` jobs of `.github/workflows/release.yml`. |
| `REL-015` | The publishing jobs of the release lane use the protected environment `release`. | The `environment: release` field of the publishing jobs. |
| `REL-016` | The release lane has no trigger for a pull request. | The `on` block of `.github/workflows/release.yml`. |
| `REL-017` | Every job of the release lane checks out the tagged commit. | The `ref` field of the checkout step of every job. |
| `REL-018` | The publishing jobs need the jobs of the gates, so a failed gate publishes nothing. | The `needs` field of the publishing jobs. |
| `REL-020` | The npm manifest is not private, and the repository gate rejects a private manifest. | `packages/typescript/package.json`; the private-package case of `//scripts/tests:repository_tests`. |
| `REL-022` | The manifest of the Python package declares the Apache-2.0 license, and the wheel carries it. | `packages/python/pyproject.toml`; the metadata cases of `//tools/packaging/tests:packaging_tests`, and the license cases of `//scripts/tests:repository_tests`. |
| `REL-023` | The manifest of the npm package declares the Apache-2.0 license, and the npm package carries it. | `packages/typescript/package.json`; the package cases of `//tools/packaging/tests:packaging_tests`, and the license cases of `//scripts/tests:repository_tests`. |
| `REL-027` | The four artifact targets exist and the build produces every one of them. | `bazel build //...`; the targets are in `bazel/packaging.bzl` and `bazel/publish.bzl`. |
| `REL-028` | The builder writes the bill of materials as a CycloneDX 1.6 JSON document, and the release lane attaches it. | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`, and the `release` job of the release lane. |
| `REL-035` | The release lane attaches the schema archive of the published bundle, and the archive is byte-identical on every platform. | `//specs/schemas:archive`; the archive cases of `//tools/publish/tests:publish_tests` compare two archives byte for byte, and the `release` job attaches the asset. |
| `REL-037` | The artifacts are deterministic: the member order, the member metadata, and the compression header are fixed. | `//tools/packaging:build_package`; the archive cases of `//tools/packaging/tests:packaging_tests` compare two archives byte for byte. |
| `REL-038` | The install tests install the artifacts in clean environments and run a consumer against both. | `//tests/packaging:python_install_test` and `//tests/packaging:npm_install_test`. |
| `REL-039` | The publishing jobs use the protected environment `release` and an identity token or a token of the environment. | The `publish-pypi` and `publish-npm` jobs of `.github/workflows/release.yml`. |
| `REL-040` | The GitHub Release carries the artifacts, the checksums, the bill of materials, the license, and the changelog. | The `release` job of `.github/workflows/release.yml`. |
| `BUILD-014` | The four artifact targets exist: `//packages/python:wheel`, `//packages/python:sdist`, `//packages/typescript:npm_package`, and `//specs/schemas:archive`. | `bazel build //...`; the rules are in `bazel/packaging.bzl` and `bazel/publish.bzl`. |
| `BUILD-023` | The builder uses the standard library of Python only, needs no third-party build backend, no package manager, and no network access, and produces the same bytes for the same sources. | `//tools/packaging:build_package`; the archive cases of `//tools/packaging/tests:packaging_tests`. |
| `API-019` | The npm package carries the compiled files and their type declarations, and a consumer imports it as an ECMAScript module. | `//packages/typescript:npm_package`; the install test `//tests/packaging:npm_install_test`. |
| `API-025` | The npm package is an ECMAScript module with no CommonJS entry. | `packages/typescript/package.json`; the install test `//tests/packaging:npm_install_test`. |
| `API-033` | The manifests of the two packages are the single source of truth of their metadata, and the repository gate rejects a manifest that misses it. | `//scripts:repository_checks`; the metadata cases of `//scripts/tests:repository_tests`. |
| `TEST-038` | The install tests install the wheel in a clean virtual environment and the npm package in a clean directory, and they run a consumer against both. | `//tests/packaging:python_install_test` and `//tests/packaging:npm_install_test`. |
| `SEC-009` | The release attaches a bill of materials. | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`, and the `release` job of the release lane attaches the file. |
| `SEC-010` | The release publishes the checksums of every artifact. | `//tools/packaging:build_package checksums`; the checksum case of `//tools/packaging/tests:packaging_tests`, and the `release` job of the release lane attaches the file. |
| `SEC-025` | The bill of materials is a CycloneDX 1.6 JSON document. | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`. |

## Traceability rules

| ID | Rule | Status |
|---|---|---|
| TRACE-001 | Requirement IDs MUST be unique across the project. | CONFIRMED |
| TRACE-002 | Every confirmed requirement MUST have a verification method. | CONFIRMED |
| TRACE-003 | Every implemented requirement MUST link to evidence. | CONFIRMED |
| TRACE-004 | Requirement changes MUST update this index in the same change. | CONFIRMED |
| TRACE-005 | Open requirements MUST be listed with the decision they need. | CONFIRMED |

## How to update

1. Add or change the requirement in its source document.
2. Assign a new ID; do not reuse a removed ID.
3. Update the family range and verification in this document.
4. Add an end-to-end trace if the requirement affects a release gate.
5. Update the open requirements table if the status is `OPEN` or `PROPOSED`.
6. Link the approving ADR or scope change for a confirmed requirement change.

## Related documents

- [Documentation index](../README.md)
- [Vision and scope](../product/vision-and-scope.md)
- [Architecture overview](../architecture/overview.md)
- [Release](../development/release.md)
- [Documentation](../development/documentation.md)
