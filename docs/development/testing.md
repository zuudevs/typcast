# Testing

Status: PROPOSED
Scope: Normative
Last updated: 2026-11-28

## Purpose

This document defines the test layers, shared fixtures, parity rules, and gates
for the MVP. The goal is to prove the contract, not only the implementation:
schema validity, model round-trips, deterministic `.typ`, cross-language parity,
compiler integration, and package installation.

## Current state

| Area | Current state |
|---|---|
| Test targets | Forty-four hand-written test targets: `//tools/codegen/tests:unit_tests`, `//tools/schemagen/tests:unit_tests`, `//tools/publish/tests:publish_tests`, `//tools/packaging/tests:packaging_tests`, `//scripts/tests:version_tests`, `//scripts/tests:release_tests`, `//scripts/tests:release_flow_tests`, `//scripts/tests:repository_tests`, `//scripts/tests:docs_tests`, `//scripts/tests:link_tests`, `//scripts:docs_checks`, `//specs/schemas:schema_tests`, `//specs/schemas:release_tag_tests`, `//packages/python/tests:model_tests`, `//packages/python/tests:validation_tests`, `//packages/python/tests:builder_tests`, `//packages/python/tests:schema_tests`, `//packages/python/tests:emitter_tests`, `//packages/python/tests:asset_tests`, `//packages/python/tests:compiler_tests`, `//packages/typescript:model_test_run`, `//packages/typescript:validation_test_run`, `//packages/typescript:builder_test_run`, `//packages/typescript:schema_test_run`, `//packages/typescript:emitter_test_run`, `//packages/typescript:asset_test_run`, `//packages/typescript:compiler_test_run`, `//tests/contract:contract_py`, `//tests/contract:contract_ts_test`, `//tests/contract:validation_py`, `//tests/contract:validation_ts_test`, `//tests/contract:builder_py`, `//tests/contract:builder_ts_test`, `//tests/contract:schema_py`, `//tests/contract:schema_ts_test`, `//tests/contract:typst_py`, `//tests/contract:typst_ts_test`, `//tests/contract:assets_py`, `//tests/contract:assets_ts_test`, `//tests/contract:compiler_py`, `//tests/contract:compiler_ts_test`, `//tests/packaging:python_install_test`, `//tests/packaging:npm_install_test`, and `//tests/schema:schema_py`. The TypeScript toolchain adds fifteen generated type-check targets. |
| Test cases | Sixteen generator cases, 12 schema generator cases, 45 publisher cases, 15 packaging cases, 15 version cases, 20 release preparation cases, 6 release rehearsal cases, 54 repository structure cases, 4 release tag cases, 32 documentation gate cases, 4 link check cases, one documentation check, one schema bundle check, 125 document model cases, 12 contract fixture cases, 28 validation cases, 6 validation contract fixture cases, 71 builder cases, 5 builder contract fixture cases, 11 schema validation cases, 7 schema contract fixture cases, 30 emitter cases, 5 emitter contract fixture cases, 29 asset cases, 4 asset contract fixture cases, 22 compiler cases, 13 compiler contract fixture cases, 4 schema stage cases, one wheel install test, and one npm install test. |
| Schema tests | `//specs/schemas:schema_tests` validates the built bundle. The validation of a schema document against the meta-schema is missing. The instance validation against the contract is implemented in the two SDKs. |
| Release tag tests | `//specs/schemas:release_tag_tests` covers the release tag pattern of the contract, so that the contract and the publisher agree on what a release tag is. |
| Publisher tests | `//tools/publish/tests:publish_tests` covers the publisher, the published identity of the built bundle, the resolution of the versioned raw URLs, and the deterministic archive. |
| Version tests | `//scripts/tests:version_tests` covers the release version check, including the contract version of every schema source. |
| Release preparation tests | `//scripts/tests:release_tests` covers the release preparation, the publication, the verification, and the cleanup. |
| Release rehearsal | `//scripts/tests:release_flow_tests` rehearses the release commit with the manifests, the schema sources, and the bundle of the build, so that the path of the release lane runs in every test lane. |
| Repository structure tests | `//scripts/tests:repository_tests` covers the rules of the repository structure checks against a synthetic repository, so that a rule cannot pass because of the state of the checkout. |
| Gate tests | `//scripts/tests:docs_tests` and `//scripts/tests:link_tests` cover the rules of the repository gate and of the external link check, including the encoding and the text hygiene rules. |
| Model tests | `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run` cover the immutability, the constructor checks, the canonical JSON form, the reader, and the round trip of the document model. |
| Validation tests | `//packages/python/tests:validation_tests` and `//packages/typescript:validation_test_run` cover the semantic rules, the configuration of the raw size limit, and the order of the diagnostics. |
| Builder tests | `//packages/python/tests:builder_tests` and `//packages/typescript:builder_test_run` cover the surface of the builder, the chaining of its methods, the normalization of the content, the defaults of the node catalog, the errors of the diagnostic taxonomy, the validation of the options objects of the TypeScript builder, the configuration of the validation run of a build, and the immutability of the snapshot that `build()` returns. |
| Contract tests | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test` read the same shared fixtures and the same manifest, so a drift in either SDK fails one of the two targets. |
| Validation contract tests | `//tests/contract:validation_py` and `//tests/contract:validation_ts_test` read the same validation fixtures and the same manifest, so a drift in the diagnostics of either SDK fails one of the two targets. |
| Builder contract tests | `//tests/contract:builder_py` and `//tests/contract:builder_ts_test` read the same builder fixtures and the same manifest, every scenario names the canonical JSON that the builder must produce, and a scenario that names a raw size limit covers the limit of a build, so a drift in the builder of either SDK fails one of the two targets. |
| Schema generator tests | `//tools/schemagen/tests:unit_tests` covers the generator that embeds the built bundle into a source file of an SDK, the sorting of the paths, the escaping of a value, and the rejection of a malformed argument. |
| Schema validation tests | `//packages/python/tests:schema_tests` and `//packages/typescript:schema_test_run` cover the validator of the subset of JSON Schema 2020-12 that the contract uses, the keywords that the contract uses and the validator does not implement, the diagnostics that the validator reports, and the relation of the validator to the model of a document. |
| Schema contract tests | `//tests/contract:schema_py` and `//tests/contract:schema_ts_test` read the same schema fixtures and the same manifest, so a drift in the diagnostics of either validator fails one of the two targets. |
| Schema stage | `//tests/schema:schema_py` walks the whole embedded contract of the Python SDK and reports a keyword that the validator does not implement, and it checks every valid document fixture and every canonical document of the builder against the contract. |
| Emitter tests | `//packages/python/tests:emitter_tests` and `//packages/typescript:emitter_test_run` cover the shape of the output, the page setup, the metadata, the block forms, the escaping rules, the list markers, the raw text of a monospace span, and the diagnostics that the emitter reports. |
| Golden `.typ` tests | `//tests/contract:typst_py` and `//tests/contract:typst_ts_test` compare the output of both SDKs with the golden files under `tests/fixtures/expected/`, so a drift in either SDK fails one of the two targets. |
| Asset tests | `//packages/python/tests:asset_tests` and `//packages/typescript:asset_test_run` cover the rules of the paths, the resolution of the root, the resolution of the files, the links, the limits, the copy into the workspace, and the diagnostics that the asset layer reports. |
| Asset contract tests | `//tests/contract:assets_py` and `//tests/contract:assets_ts_test` read the same asset fixtures and the same manifest, so a drift in the resolution or in the diagnostics of either SDK fails one of the two targets. |
| Compiler tests | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run` cover the discovery of the compiler, the version check, the command, the workspace, the assets, the output, the timeout, and the diagnostics that the adapter reports. |
| Compiler contract tests | `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test` read the same compiler manifest and the same fake compiler, so a drift in the command or in the diagnostics of either SDK fails one of the two targets. |
| Parity tests | The serialization parity of the document IR and the diagnostic parity of the validation engine are covered by the contract runners. The `.typ` parity is covered by the two emitter contract runners, which compare their output with the same golden file. The asset parity is covered by the two asset contract runners, which compare their resolution and their diagnostics with the same manifest. The compiler parity is covered by the two compiler contract runners, which compare the command, the workspace, and the diagnostics with the same manifest. |
| Compiler integration | The fake compiler of `tests/compiler/fake_typst.py` replaces the Typst CLI, so the adapter is tested without a Typst installation and without a network. The local development machine has `typst 0.15.1`, the tested version. |
| Install tests | `//tests/packaging:python_install_test` and `//tests/packaging:npm_install_test` install the wheel and the npm package in clean environments and run a consumer against both. |
| Packaging tests | `//tools/packaging/tests:packaging_tests` covers the archives, the metadata of the Python package, the manifest of the npm package, the checksums, and the bill of materials. |
| CI | The pull request and main lanes run the build, the test lane, the clean checkout build, and the documentation gate on Windows and Linux. |

The current `--test_filter` is ignored by the `py_test`; all sixteen cases run. Do
not rely on filtering for local iteration.

## Schema bundle test

`//specs/schemas:schema_tests` runs against the bundle that
`//specs/schemas:schema_bundle` produces, because the bundle is the
authoritative artifact set.

```shell
bazel test //specs/schemas:schema_tests
```

| Check | Rule |
|---|---|
| Encoding | UTF-8 JSON without a byte order mark. |
| Dialect | `$schema` is draft 2020-12. |
| Identity | An absolute, unique `$id` that matches the published versioned raw URL. |
| References | Every relative `$ref` resolves inside the bundle. |
| Closed objects | `additionalProperties: false` or `unevaluatedProperties: false`. |
| Required fields | A `required` list whose entries exist in `properties`. |
| Discriminators | A `type` discriminator with unique `const` values in every union. |
| File set | The bundle carries exactly the six published files. |

The bundle satisfies every rule. The test no longer tracks violations: an
unexplained violation fails the target, and the check also fails when a
published file is missing or when the bundle carries an unexpected file.

## Release tag test

`//specs/schemas:release_tag_tests` covers the release tag pattern of the
contract. The pattern must match the whole tag, so a suffix such as
`v1.0.0-invalid` is not a release tag, and it must stay identical to the
pattern of the publisher, so that the contract and the publisher agree on
what a release tag is. The documentation gate applies the same rule to the
version of every raw URL reference of a document, and
`//scripts/tests:docs_tests` covers that rule.

```shell
bazel test //specs/schemas:release_tag_tests
```

| Tag | Result |
|---|---|
| `v1.0.0`, `v0.1.0`, `v12.34.56` | Valid. |
| `v1.0.0-invalid`, `v1.0.0garbage`, `v1.0.0anything` | Invalid. |
| `1.0.0`, `main`, `v`, empty | Invalid. |
| `v1.0`, `v1`, `v1.0.0.0` | Invalid. |

## Test layers

| Layer | Purpose | Runs on |
|---|---|---|
| Unit | Generator, parser, validator, builder, emitter, diagnostics. | Every PR. |
| Schema | Bundle validation and instance validation against the contract. | Every PR. |
| Contract | Model serialization, deserialization, and round-trip. | Every PR. |
| Golden `.typ` | Exact emitter output for shared fixtures. | Every PR. |
| Cross-language parity | Python and TypeScript produce identical output and diagnostics. | Every PR. |
| Negative | Invalid schema, missing fields, unsafe paths, missing compiler, timeout. | Every PR for pure cases; compiler cases on main/release. |
| Compiler integration | Emit, workspace, Typst CLI, PDF validity. | Main and release; PR when Typst is available. |
| Install and consumer | Wheel and npm tarball in a clean environment. | Main and release. |
| Compatibility | OS, Python, Node, and Typst matrix. | Main and release. |

## Test lanes

```mermaid
flowchart LR
  PR["PR fast lane"] --> U["Unit"]
  PR --> S["Schema"]
  PR --> C["Contract"]
  PR --> G["Golden"]
  PR --> P["Parity"]
  PR --> N["Negative"]
  M["Main full lane"] --> PR
  M --> I["Compiler integration"]
  M --> L["Install and consumer"]
  M --> X["Compatibility matrix"]
  R["Release lane"] --> M
  R --> A["Artifact verification"]
```

## Shared fixtures

```text
tests/
  fixtures/
    BUILD.bazel
    documents/
      manifest.json
      minimal.json
      full.json
      nested.json
      empty-collections.json
      modules.json
      unicode.json
      patch-version.json
      large-number.json
      malformed.txt
      root-array.json
      missing-version.json
      unsupported-version.json
      malformed-version.json
      unknown-root-field.json
      missing-metadata.json
      unknown-node-field.json
      unknown-discriminator.json
      inherited-discriminator.json
      invalid-orientation.json
      invalid-length.json
      invalid-heading-level.json
      empty-content.json
      empty-text.json
      invalid-module-alias.json
      module-alias-and-items.json
      invalid-date.json
      invalid-title-length.json
      invalid-type.json
    validation/
      manifest.json
      valid/
        minimal.json
        table.json
        modules.json
        raw-at-limit.json
      invalid/
        table-row-short.json
        table-row-long.json
        module-alias-duplicate.json
        raw-block-over-limit.json
        raw-span-over-limit.json
        multiple-problems.json
    builder/
      manifest.json
      expected/
        defaults.json
        full-example.json
        modules-and-image.json
        raw-at-limit.json
        span-helpers.json
    schema/
      manifest.json
      valid/
        minimal.json
        every-node.json
      invalid/
        unknown-root-field.json
        missing-metadata.json
        metadata-not-an-object.json
        ...
    expected/
      minimal.typ
      full.typ
      ...
    assets/
      manifest.json
      root/
        figures/
          revenue.png
          chart.png
        modules/
          report.typ
          format.typ
        notes.txt
  contract/
    BUILD.bazel
    contract.test.mts
    node_shims.d.ts
    test_contract.py
    validation.test.mts
    test_validation.py
    builder.test.mts
    test_builder.py
    schema.test.mts
    test_schema.py
    typst.test.mts
    test_typst.py
    assets.test.mts
    test_assets.py
  schema/
    BUILD.bazel
    test_schema.py
```

The `expected/` directory holds the golden `.typ` files of the emitter, and the
`integration/` directory is reserved for the compiler tests. It does not exist
yet.

The `manifest.json` of the fixture directory is the index of the fixtures. It
names the valid fixtures and the negative fixtures, and every negative fixture
carries the diagnostic code, the diagnostic message, and the diagnostic details
that both SDKs must report:

```json
{
  "version": 1,
  "valid": [{ "file": "minimal.json" }],
  "invalid": [
    {
      "file": "invalid-date.json",
      "code": "TYPCAST-VAL-0011",
      "message": "'/date' is not a calendar date: '2026-02-30'.",
      "details": { "value": "2026-02-30" }
    }
  ]
}
```

Rules:

- Fixtures are language-neutral JSON.
- Expected `.typ` files are shared by both SDKs.
- Fixtures cover every block and span type.
- Fixtures cover empty and optional fields.
- Fixtures cover Unicode text.
- Fixtures cover paths with `/` and Windows-normalized input.
- Fixtures cover raw content and module imports.
- Fixtures cover the number domain of the IR, so that both SDKs write the same
  text for a large, a fractional, and an exponential number.
- The manifest and the fixture directory must list the same files, so a fixture
  that no runner reads fails the contract tests.
- The manifest names the message and the details of every negative fixture, so
  that a drift in the wording of a diagnostic fails the contract tests. The
  reason of the parser of the runtime is no expectation of the manifest,
  because the two parsers word their reason differently.
- A fixture change requires a review of expected output.

The validation fixtures live in their own directory, `tests/fixtures/validation/`,
because their manifest describes a different contract: a valid fixture must
report no diagnostic, and a negative fixture must report exactly the
diagnostics that the manifest names, in the order the engine reports them. A
fixture may name a raw size limit through `maxRawBytes`, so that the suite
covers the limit of a call without committing a file of one MiB.

The builder fixtures live in `tests/fixtures/builder/`, and their manifest
describes the contract of the builder: every scenario names the operations of
the builder and the canonical JSON that the builder must produce. A scenario
may name a raw size limit through `maxRawBytes`, and the runner builds the
scenario with that limit. A scenario that expects a diagnostic names no file,
because the build of the scenario fails and produces no document, and it names
the code, the path, the message, and the details of the diagnostic that both
SDKs must report.

The schema fixtures live in `tests/fixtures/schema/`, and their manifest
describes the contract of the instance validation: a valid fixture must report
no diagnostic, and a negative fixture must report exactly the diagnostics that
the manifest names, in the order the validator reports them. The manifest names
the code, the path, the message, and the details of every diagnostic, so a
drift in the wording of a validator fails the contract tests.

The asset fixtures live in `tests/fixtures/assets/`, and their manifest
describes the contract of the asset layer. The directory holds the root of the
assets and the files that the cases name. A case names the references of a
document, and it names either the files that the layer must resolve or the
diagnostic that the layer must report. The manifest names the code, the path,
the message, and the details of every diagnostic, so a drift in the rules of the
path or in the wording of a diagnostic fails the contract tests. The runners
copy the root into a temporary directory, because the tree of the runfiles
holds a link for every file and the layer rejects a link that points outside
the root.

The fixtures carry the paths of the document IR, such as `modules/report.typ`.
The rules of the path normalization and of the Windows path input belong to the
asset layer, and they are covered by the asset fixtures.

## Golden files

- Compare bytes, not normalized text.
- Expected files use UTF-8 without BOM and LF.
- Expected files end with one newline.
- Update a golden file only with an explicit explanation of the output change.
- A golden update that changes formatting without a semantic reason must be
  rejected.
- Golden files are not generated during the test run; they are reviewed source
  artifacts.

The golden files of the emitter live under `tests/fixtures/expected/`, and one
file belongs to one document fixture under `tests/fixtures/documents/`. The
name of the golden file is the name of the document fixture with the
extension `.typ`. Both SDKs compare their output with the same golden file, so
the file is the single source of truth of the output contract.

## Parity tests

For each shared fixture:

1. Deserialize the JSON in Python and TypeScript.
2. Validate both models.
3. Emit `.typ` from both.
4. Compare bytes.
5. Trigger the same negative case in both.
6. Compare diagnostics on code, severity, phase, path, location, details, and
   message.
7. Exclude raw compiler output from comparison.

The parity test must not compare implementation-specific object representations.

The document IR part of the rule is implemented. `//tests/contract:contract_py`
and `//tests/contract:contract_ts_test` read the same fixtures and the same
manifest, write every valid fixture back byte for byte, and compare the
diagnostic code, the diagnostic message, and the diagnostic details of every
negative fixture. The validation part of the rule is implemented as well:
`//tests/contract:validation_py` and `//tests/contract:validation_ts_test`
read the same validation fixtures and the same manifest, and compare the
diagnostic code, the diagnostic path, the diagnostic message, and the
diagnostic details of every negative fixture. The builder part of the rule is
implemented as well: `//tests/contract:builder_py` and
`//tests/contract:builder_ts_test` read the same builder fixtures and the same
manifest, build every scenario with the builder of their own SDK, compare the
canonical JSON of the document byte for byte, and compare the diagnostic of
every scenario whose build must fail. The schema part of the rule is
implemented as well: `//tests/contract:schema_py` and
`//tests/contract:schema_ts_test` read the same schema fixtures and the same
manifest, validate every fixture with the validator of their own SDK, and
compare the diagnostic code, the diagnostic path, the diagnostic message, and
the diagnostic details of every negative fixture. The `.typ` part of the rule is
implemented as well: `//tests/contract:typst_py` and
`//tests/contract:typst_ts_test` read the same document fixtures and the same
golden files, emit the source with the emitter of their own SDK, and compare
their output with the golden file byte for byte. The asset part of the rule is
implemented as well: `//tests/contract:assets_py` and
`//tests/contract:assets_ts_test` read the same asset fixtures and the same
manifest, resolve the files of every case with the layer of their own SDK, and
compare the diagnostic code, the diagnostic path, the diagnostic message, and
the diagnostic details of every case that must fail.

## Compiler integration

The compiler lane:

- Creates a temporary workspace.
- Copies assets.
- Runs `typst compile` with the supported version.
- Checks exit status.
- Checks the PDF header `%PDF-`.
- Checks that the PDF is non-empty.
- Checks that the requested output path exists when applicable.
- Checks that no partial output remains on failure.
- Runs with a timeout.

The tests of the adapter do not need a Typst installation. The fake compiler
of `tests/compiler/fake_typst.py` answers the version query and the
compilation, and the scenario of the fake comes from the environment of the
process:

| Variable | Effect |
|---|---|
| `TYPCAST_FAKE_VERSION` | The version that the fake reports. |
| `TYPCAST_FAKE_VERSION_OUTPUT` | The raw output of the version query, which replaces the version line. |
| `TYPCAST_FAKE_EXIT_CODE` | The status that the fake returns. |
| `TYPCAST_FAKE_STDOUT` | The standard output of the fake. |
| `TYPCAST_FAKE_STDERR` | The standard error of the fake. |
| `TYPCAST_FAKE_OUTPUT` | The content of the output file of the fake, which replaces the PDF. |
| `TYPCAST_FAKE_SLEEP` | The number of seconds that the fake waits, which covers the timeout. |
| `TYPCAST_FAKE_RECORD` | The path of the file that holds the arguments, the working directory, and the files of the workspace of the last invocation. |

The fake inherits the environment of the caller, so the tests set the scenario
of one case and restore the environment afterwards.

PDF bytes are not compared across platforms. Page count or visual regression is
Post-MVP unless a dependency-free check is available.

## Negative cases

| Case | Expected result |
|---|---|
| Unknown field | `TYPCAST-VAL-0002` |
| Missing required field | `TYPCAST-VAL-0001` |
| Invalid discriminator | `TYPCAST-VAL-0003` |
| Invalid heading level | `TYPCAST-VAL-0005` |
| Table shape mismatch | `TYPCAST-VAL-0007` |
| Duplicate module alias | `TYPCAST-VAL-0008` |
| Raw content over the size limit | `TYPCAST-VAL-0010` |
| Invalid raw size limit | `TYPCAST-CONFIG-0004` |
| Instance breaks a rule of the schema contract | `TYPCAST-SCH-0001` |
| Schema uses a keyword that the validator does not implement | `TYPCAST-SCH-0002` |
| Unknown block or span type at the emission | `TYPCAST-EMIT-0002` |
| Value that the raw text of Typst cannot hold | `TYPCAST-EMIT-0003` |
| Absolute asset path | `TYPCAST-VAL-0012` or `TYPCAST-IO-0003` |
| Path traversal | `TYPCAST-IO-0002` |
| Missing asset | `TYPCAST-IO-0001` |
| Missing compiler | `TYPCAST-COMPILER-0001` |
| Unsupported compiler | `TYPCAST-COMPILER-0002` |
| Compiler timeout | `TYPCAST-COMPILER-0003` |
| Compiler syntax error | `TYPCAST-COMPILER-0004` |
| Invalid output | `TYPCAST-COMPILER-0005` |

## Install and consumer tests

The install tests install the artifacts of the release in clean environments and
run a consumer against the installation.

- `//tests/packaging:python_install_test` creates a clean virtual environment,
  installs the wheel with the client of pip, runs `pip check`, and runs a
  consumer that checks the version, the location of the installation, the
  license, and the emitter.
- `//tests/packaging:npm_install_test` installs the npm archive with the client
  of npm in a clean directory, checks the compiled files, the type
  declarations, and the license of the installation, and runs a consumer that
  imports the package by its name.

Neither test needs a network access: the client installs a local archive, and
the packages have no dependency.

The rules of the install tests are:

- Build a wheel and install it into a clean virtual environment.
- Import `typcast` and run a minimal document.
- Build an npm tarball and install it into a clean project.
- Import the package with ESM.
- Run a minimal TypeScript consumer.
- Verify that no development dependency is required at runtime.
- Verify package metadata and license files.

## Coverage and quality

The MVP uses critical-path coverage instead of a numeric threshold. The
following MUST be covered:

- Every public builder method.
- Every block and span type.
- Every diagnostic code.
- Every serialization path.
- Every compiler failure mode.
- Every asset rejection rule.

A numeric coverage percentage is not a release gate in the MVP. A coverage
threshold may be added in a later minor version once the suite stabilizes.

## Flaky tests

- Compiler tests must have a timeout and a deterministic fixture.
- Network access is not allowed in tests.
- Time-dependent output is not allowed.
- Tests must not depend on the order of parallel execution.
- A flaky test must be fixed or quarantined with an issue; it must not be
  silently retried.
- CI does not retry failed tests automatically. A quarantined test is reported
  separately from the pass/fail result and is tracked by an issue.
- A test that requires an automatic retry is `DEFERRED` to a later phase and
  must document why the retry is necessary.

## Requirements

| ID | Requirement | Status | Verification |
|---|---|---|---|
| TEST-001 | The MVP MUST have unit, schema, contract, golden, parity, compiler, install, and negative tests. | CONFIRMED | Test inventory. |
| TEST-002 | Shared fixtures MUST be language-neutral. | IMPLEMENTED | The fixtures under `tests/fixtures/documents/`; both contract runners read the same files. |
| TEST-003 | Golden tests MUST compare bytes. | CONFIRMED | Test implementation. |
| TEST-004 | Golden files MUST use UTF-8 without BOM and LF. | CONFIRMED | Byte check. |
| TEST-005 | Python and TypeScript MUST produce identical `.typ` output. | CONFIRMED | Parity test. |
| TEST-006 | Diagnostics parity MUST compare stable fields. | CONFIRMED | Parity test. |
| TEST-007 | Compiler integration MUST run on main and release. | CONFIRMED | CI review. |
| TEST-008 | Compiler integration MAY be skipped locally when Typst is missing. | CONFIRMED | Test behavior. |
| TEST-009 | Install tests MUST use a clean environment. | CONFIRMED | CI review. |
| TEST-010 | Negative tests MUST cover every documented diagnostic family. | CONFIRMED | Test inventory. |
| TEST-011 | Tests MUST NOT require network access. | CONFIRMED | CI review. |
| TEST-012 | Tests MUST NOT depend on execution order. | CONFIRMED | CI review. |
| TEST-013 | Flaky tests MUST be fixed or quarantined. | CONFIRMED | Process review. |
| TEST-014 | The MVP MUST use critical-path coverage instead of a numeric threshold, covering every public method, node type, diagnostic code, and failure mode. | CONFIRMED | Coverage inventory. |
| TEST-015 | CI MUST NOT retry failed tests automatically; quarantined tests MUST be reported separately and tracked by an issue. | CONFIRMED | CI review. |
| TEST-016 | Schema tests MUST validate the bundle and every `$ref`. | IMPLEMENTED | `//specs/schemas:schema_tests`; 6 bundle files checked, 0 violations, and the file set is checked. The release tag pattern of the identity rule is covered by `//specs/schemas:release_tag_tests`. |
| TEST-017 | Contract tests MUST cover round-trip serialization. | IMPLEMENTED | `//tests/contract:contract_py` and `//tests/contract:contract_ts_test`; the round-trip cases of the model tests. |
| TEST-018 | Tests MUST cover every block and span type. | IMPLEMENTED | The shared fixtures cover the seven block types and the seven inline span types; `//packages/python/tests:model_tests` and `//packages/typescript:model_test_run` serialize every type. |
| TEST-019 | Tests MUST cover Unicode and escaping. | CONFIRMED | Golden test. |
| TEST-020 | Tests MUST cover path traversal and absolute paths. | CONFIRMED | Negative test. |
| TEST-021 | Tests MUST cover compiler timeout and missing compiler. | IMPLEMENTED | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the timeout and missing-compiler cases of both SDKs, and the fixtures of `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`. |
| TEST-022 | Tests MUST cover partial output cleanup. | IMPLEMENTED | `//packages/python/tests:compiler_tests` and `//packages/typescript:compiler_test_run`; the output cases of both SDKs. |
| TEST-023 | Tests MUST cover package installation from wheel and npm tarball. | CONFIRMED | Install test. |
| TEST-024 | Test reports MUST be retained as CI artifacts for 14 days. | CONFIRMED | CI review. |
| TEST-025 | The test matrix MUST include Windows and Linux. | IMPLEMENTED | The build and test lanes of the workflows run on `windows-latest` and `ubuntu-latest`; the first run passed on both. |
| TEST-026 | The publisher MUST be covered by unit tests and by an integration test against the built bundle. | IMPLEMENTED | `//tools/publish/tests:publish_tests`; 41 cases. |
| TEST-027 | The release version check MUST be covered by unit tests. | IMPLEMENTED | `//scripts/tests:version_tests`; 15 cases. |
| TEST-028 | The resolution of the versioned raw URLs MUST be covered by a test that serves the published files from a local server. | IMPLEMENTED | `//tools/publish/tests:publish_tests`; the publisher tests use a local server, so the test suite needs no network access. |
| TEST-029 | The schema archive MUST be covered by tests for its content, its member metadata, and its byte-for-byte determinism. | IMPLEMENTED | `//tools/publish/tests:publish_tests`; the archive cases compare two archives and the metadata of every member. |
| TEST-030 | The rules of the repository gate and of the external link check MUST be covered by unit tests, including the encoding and the text hygiene rules. | IMPLEMENTED | `//scripts/tests:docs_tests`; `//scripts/tests:link_tests`. |
| TEST-031 | The release preparation MUST be covered by unit tests for the version bump, the publication, the verification, and the cleanup. | IMPLEMENTED | `//scripts/tests:release_tests`; 20 cases. |
| TEST-032 | The release preparation MUST be rehearsed end to end with the manifests, the schema sources, and the bundle of the build, so that the path of the release lane runs in the test lane. | IMPLEMENTED | `//scripts/tests:release_flow_tests`; 6 cases. |
| TEST-033 | The validation fixtures MUST be shared by both SDKs, and the validation contract runners MUST compare the diagnostics of every negative validation fixture, in the order the engine reports them. | IMPLEMENTED | `//tests/contract:validation_py` and `//tests/contract:validation_ts_test`; the fixtures under `tests/fixtures/validation/` and the manifest that names the diagnostics of every negative fixture. |
| TEST-034 | The schema fixtures MUST be shared by both SDKs, and the schema contract runners MUST compare the diagnostics of every negative schema fixture, in the order the validator reports them. | IMPLEMENTED | `//tests/contract:schema_py` and `//tests/contract:schema_ts_test`; the fixtures under `tests/fixtures/schema/` and the manifest that names the diagnostics of every negative fixture, and the stage `//tests/schema:schema_py`, which walks the whole embedded contract. |
| TEST-035 | The golden Typst files MUST be shared by both SDKs, and every valid document fixture MUST have one. | IMPLEMENTED | `//tests/contract:typst_py` and `//tests/contract:typst_ts_test`; the golden files under `tests/fixtures/expected/`, one for every valid document fixture of the manifest under `tests/fixtures/documents/`. |
| TEST-036 | The asset fixtures MUST be shared by both SDKs, and the asset contract runners MUST compare the resolved files and the diagnostics of every asset fixture. | IMPLEMENTED | `//tests/contract:assets_py` and `//tests/contract:assets_ts_test`; the fixtures under `tests/fixtures/assets/` and the manifest that names the cases and the diagnostics of every case that must fail. |
| TEST-037 | The compiler fixtures MUST be shared by both SDKs, and the compiler contract runners MUST compare the command, the workspace, and the diagnostics of every compiler fixture. | IMPLEMENTED | `//tests/contract:compiler_py` and `//tests/contract:compiler_ts_test`; the fixtures under `tests/fixtures/compiler/` and the manifest that names the cases, the command, the workspace, and the diagnostics of every case that must fail, and the fake compiler under `tests/compiler/`. |
| TEST-038 | The artifacts of the release MUST be installed in clean environments, and a consumer MUST run against the installation of the wheel and against the installation of the npm package. | IMPLEMENTED | `//tests/packaging:python_install_test` and `//tests/packaging:npm_install_test`; the consumer of each test checks the version, the location, the license, and the emitter. |

## Open questions

- Should compiler tests run on PRs when Typst is available?
- Should PDF page count be checked in the MVP?
- Should visual regression be added before or after `1.0.0`?
- Should a numeric coverage threshold be introduced after the suite stabilizes?

## Related documents

- [Build](build.md)
- [Benchmarking](benchmarking.md)
- [CI/CD](ci-cd.md)
- [Document IR](../specifications/document-ir.md)
- [Diagnostics](../specifications/diagnostics.md)
- [Emitter](../specifications/emitter.md)
- [Assets](../specifications/assets.md)
- [ADR-0019](../decisions/ADR-0019-test-and-benchmark-policy.md)
- [ADR-0028](../decisions/ADR-0028-typst-emitter.md)
- [ADR-0029](../decisions/ADR-0029-asset-layer.md)
