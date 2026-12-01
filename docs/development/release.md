# Release

Status: CONFIRMED / PROPOSED
Scope: Normative
Last updated: 2026-12-01

## Purpose

This document defines how Typcast packages, versions, verifies, and publishes
the MVP. The verification lane is active in the repository, the packaging
targets build the three artifacts of the release, and the release lane
publishes them to PyPI and to npm and creates the GitHub Release. No release
has run yet, because no tag exists.

## Release model

Typcast uses lockstep SemVer:

- Python package, npm package, and schema share one version.
- Git tags use `vX.Y.Z`.
- Pre-releases use `vX.Y.Z-alpha.N` or `vX.Y.Z-beta.N`.
- The first stable release is `1.0.0`.
- A pre-release may be published before `1.0.0`, but it does not satisfy the
  stable release gate.
- The schema is published from the tagged commit under `specs/schemas/` and is
  referenced through versioned raw URLs at that tag.

The pre-release form of the tag is a rule of the model, but the tooling of the
repository accepts only the stable form today. `//scripts:check_version`, the
publisher of the schemas, the contract test of the schemas, and the
documentation gate read the tag with the pattern `^v\d+\.\d+\.\d+$`, so a tag
such as `v1.0.0-alpha.1` is refused by all four of them. The release lane
therefore supports the stable form only, and the lane and the documentation do
not change the pattern of the tag. The support of the pre-release form is a
separate change, because it touches the version check, the publisher, the
contract of the schema, and the rules of the two registries, and because the
rules of the version live in several places that must not drift apart.

## Artifacts

| Artifact | Format | Target | Channel |
|---|---|---|---|
| Python wheel | `.whl` | `//packages/python:wheel` | PyPI |
| Python sdist | `.tar.gz` | `//packages/python:sdist` | PyPI |
| npm package | `.tgz` | `//packages/typescript:npm_package` | npm |
| Schema archive | `.tar.gz` | `//specs/schemas:archive` | GitHub Release |
| Published schema bundle | JSON files under `specs/schemas/` | `//specs/schemas:schema_bundle` | Tagged commit |
| Checksums | `SHA256SUMS` | Release assembly | GitHub Release |
| SBOM | CycloneDX 1.6 JSON | Release assembly | GitHub Release |
| License | `LICENSE` | Repository | GitHub Release and packages |
| Changelog | `CHANGELOG.md` | Repository | GitHub Release |

The target names and artifact set are `CONFIRMED`. The schema archive is a
gzip-compressed tarball so that it is identical on Windows and Linux. The
published schema bundle is the same file set, committed to the tagged commit so
that the versioned raw URLs resolve.

## The packages

The three packages are built by the build of the repository. The rules are in
`bazel/packaging.bzl`, and the builder is `//tools/packaging:build_package`.

```shell
bazel build //packages/python:wheel //packages/python:sdist //packages/typescript:npm_package
```

The builder uses the standard library of Python only, so the build needs no
third-party build backend, no package manager, and no network access.

The artifacts are deterministic:

| Property | Rule |
|---|---|
| Member order | The sorted order of the names. |
| Member metadata | No modification time, no owner, mode `0644`. |
| Gzip header | No modification time and no file name. |
| Zip file | The modification time is the first moment that the format holds, and the system of every member is Unix. |
| Content | The bytes of the source, unchanged. |

The build writes a directory that holds the artifact, because the name of an
artifact carries the version of the package, and the version is known when the
artifact is written and not when the build graph is loaded.

| Target | Artifact | Members |
|---|---|---|
| `//packages/python:wheel` | `typcast-<VERSION>-py3-none-any.whl` | The package, the metadata of the distribution, the metadata of the wheel, the license, and the record of the files. |
| `//packages/python:sdist` | `typcast-<VERSION>.tar.gz` | The manifest, the readme, the license, the metadata of the distribution, and the sources in the layout of the repository. |
| `//packages/typescript:npm_package` | `typcast-<VERSION>.tgz` | The manifest without the flag `private`, the readme, the license, and the compiled files with their type declarations. |

### The install tests

The release gate runs the install tests before it publishes. The test of the
wheel creates a clean virtual environment, installs the wheel with the client
of pip, and runs a consumer against the installation. The test of the npm
package installs the archive with the client of npm in a clean directory, and
runs a consumer that imports the package by its name.

```shell
bazel test //tests/packaging:python_install_test //tests/packaging:npm_install_test
```

The consumer checks the version of the package, that the package comes from
the environment of the test, that the license travels with the package, and
that the public API builds a document and emits its Typst source. The tests
need no network access.

## Package metadata

### Python

`packages/python/pyproject.toml` must include:

- `name = "typcast"`.
- `version` matching the release tag.
- `description`.
- `readme`.
- `requires-python = ">=3.11"`.
- `license = "Apache-2.0"`.
- Authors or maintainers.
- Project URLs.
- Classifiers.
- Runtime dependencies, if any.
- `license-files`.

The wheel and sdist must include `LICENSE`.

The manifest names the readme and the files of the license with paths that are
relative to the package, so every package carries a readme of its own and a
copy of the file `LICENSE`. The repository gate rejects a copy of the license
that differs from the file of the root.

### npm

`packages/typescript/package.json` must include:

- `name = "typcast"`.
- `version` matching the release tag.
- `description`.
- `license = "Apache-2.0"`.
- `type = "module"`.
- `engines.node = ">=22"`.
- `exports` with ESM and types.
- `main`, `module`, and `types` where applicable.
- `files` with the published files.
- `repository`, `homepage`, and `bugs`.
- `sideEffects = false`.
- `private` removed.

The npm tarball must include `LICENSE`.

The current manifest name is `typcast`, and the repository checks reject a
different one. The `private` flag is removed, because the registry refuses a
private package.

## Version consistency

Before publishing, the release job checks:

- `MODULE.bazel` module version.
- Root `package.json` workspace version.
- `packages/python/pyproject.toml` version.
- `packages/typescript/package.json` version.
- The git tag without the `v` prefix.
- The changelog entry.
- The schema version in the release notes.
- The contract version in the `$id` of every schema source.
- The tagged commit contains the complete published schema bundle under
  `specs/schemas/`.

Any mismatch fails the release.

`//scripts:check_version` performs the version part of the check. It compares
the four manifests, the contract version of every schema source, and the
changelog with the tag, and it reports every mismatch at once.

```shell
bazel run //scripts:check_version -- --version v1.0.0
```

The check runs with the hermetic Python toolchain and needs no network access.
The release lane runs it before it builds the tagged commit.

## Preparing the release commit

The release commit is the commit that the release tag points at. It carries
the published schema bundle under `specs/schemas/`, so that every versioned
raw URL resolves at the tag.

`//scripts:prepare_release` prepares that commit. It sets the release version
in every manifest and in every schema source, publishes the built bundle
under `specs/schemas/`, and verifies the result. The command creates neither
a commit nor a tag.

The procedure has six steps.

1. Write the changelog entry of the release. The command refuses to run
   without it, because a release without an entry has no notes.

2. Set the version and build the bundle. The build carries the identity of
   the sources, so it must run after the version is set.

   ```shell
   bazel run //scripts:prepare_release -- --version v1.0.0 --root "$PWD"
   bazel build //specs/schemas:schema_bundle //specs/schemas:schema_manifest
   ```

3. Publish the bundle and verify the result. The command reports a mismatch
   between the published bundle and the build, and a mismatch between the
   archive of the published bundle and the archive of the build.

   ```shell
   bazel run //scripts:prepare_release -- --version v1.0.0 --root "$PWD" \
     --bundle "$PWD/bazel-bin/specs/schemas" \
     --manifest "$PWD/bazel-bin/specs/schemas/schema_manifest.txt"
   ```

4. Commit the result and tag it.

   ```shell
   git add -A
   git commit -m "release: v1.0.0"
   git tag v1.0.0
   git push origin v1.0.0
   ```

5. Remove the generated published files and commit the removal. The published
   bundle is a release artifact, and the development branch must not carry the
   files that the build generates (`BUILD-009`, `REPO-007`). The cleanup
   changes no version and no source, so it is safe to run on the development
   branch.

   ```shell
   bazel run //scripts:prepare_release -- --version v1.0.0 --root "$PWD" \
     --manifest "$PWD/bazel-bin/specs/schemas/schema_manifest.txt" --clean
   git add -A
   git commit -m "chore(release): remove the generated published bundle"
   git push origin main
   ```

6. Watch the release lane. It checks out the tag and verifies the release.

The tag points at the release commit, so the published bundle stays reachable
at the versioned raw URLs, whatever happens to the development branch
afterwards.

The command is idempotent: a second run reports no change. The `--dry-run`
flag reports the changes without writing them.

### The rehearsal of the release commit

`//scripts/tests:release_flow_tests` rehearses the procedure. It copies the
real manifests, the real schema sources, and the bundle of the build into a
temporary tree, prepares the release there, and checks the published bundle,
the identities, the archive, and the cleanup. The test never writes into the
checkout, and it publishes nothing.

The rehearsal runs in `bazel test //...`, so the path of the release lane runs
on Windows and Linux in every test lane, before the first tag exists.

### What the release commit carries

| File | Change |
|---|---|
| `MODULE.bazel`, `package.json`, `packages/python/pyproject.toml`, `packages/typescript/package.json` | The release version. |
| `specs/schemas/validator.schema.json`, `specs/schemas/definitions/bound.schema.json`, `specs/schemas/definitions/node.schema.json` | The identity of the release tag. The published file has the same content, so the file does not change when the version is already set. |
| `specs/schemas/templates/api/types/alignment.schema.json.tmpl`, `length.schema.json.tmpl`, `paper.schema.json.tmpl` | The identity of the release tag, which is the contract version. The versions are lockstep (`REL-001`). |
| `specs/schemas/api/types/alignment.schema.json`, `length.schema.json`, `paper.schema.json` | The published files of the generated schemas. They are new files in the release commit. |

The three generated files are the only files that the published bundle adds
to the repository. The cleanup of step five removes them again, so the
development branch carries the sources and the templates only.

## Schema distribution

The canonical URL of a published schema file is:

```text
https://raw.githubusercontent.com/zuudevs/typcast/<VERSION>/specs/schemas/<SCHEMA_FILE>
```

- `<VERSION>` is the release tag, for example `v1.0.0`.
- `<SCHEMA_FILE>` is the path of the schema file relative to `specs/schemas/`.
- A `main` URL is a development reference only and is never a stable
  reference.
- A published tag is immutable. The tag MUST NOT be moved, reused, or deleted.
- The MVP does not register, host, or operate a dedicated schema domain.

The release prepares a release commit before it creates the tag. That commit
publishes the built bundle under `specs/schemas/` and sets the schema `$id`
values to the versioned raw URLs of the release. The tag points at that commit,
so every schema file and every `$ref` target resolves at the same tag.

The published paths and their sources are listed in
`specifications/schema.md`.

### Publishing the bundle

`//tools/publish:publish_schemas` writes the published bundle. It reads the
file list from the bundle manifest, so it publishes exactly the files of
`//specs/schemas:schema_bundle` and nothing else.

```shell
bazel build //specs/schemas:schema_bundle //specs/schemas:schema_manifest
bazel-bin/tools/publish/publish_schemas.exe publish \
  --version v1.0.0 \
  --input bazel-bin/specs/schemas \
  --manifest bazel-bin/specs/schemas/schema_manifest.txt \
  --output specs/schemas
```

The publisher sets the `$id` of every file to its versioned raw URL and keeps
the relative path of the file. It rejects a version that is not a release tag,
so a `main` URL can never be published.

The release lane verifies the result against the build before the tag is
created.

```shell
bazel-bin/tools/publish/publish_schemas.exe check \
  --version v1.0.0 \
  --input bazel-bin/specs/schemas \
  --manifest bazel-bin/specs/schemas/schema_manifest.txt \
  --published specs/schemas
```

The check reports a missing file, a file that differs from the build, and a
file that the bundle does not contain. It fails the release when any of them
is found.

### Verifying the published URLs

The release lane also fetches every published schema from its versioned raw
URL and compares the served bytes with the file that the tagged commit
carries.

```shell
bazel-bin/tools/publish/publish_schemas.exe verify \
  --version v1.0.0 \
  --manifest bazel-bin/specs/schemas/schema_manifest.txt \
  --published specs/schemas
```

A file that does not resolve, or that resolves to a different content, fails
the check. The command uses the network, so it belongs to the release lane and
not to the repository checks.

### The schema archive

`//specs/schemas:archive` packages the bundle as a gzip-compressed tarball for
the GitHub Release asset.

```shell
bazel build //specs/schemas:archive
```

The archive is deterministic: the member order, the member metadata, and the
gzip header are fixed, so the bytes and the checksum of the asset are the same
on Windows and on Linux. The rules are listed in `development/build.md`.

The release lane archives the published bundle of the tagged commit, so that
the asset carries exactly the files that the versioned raw URLs serve.

```shell
bazel-bin/tools/publish/publish_schemas.exe archive \
  --input specs/schemas \
  --manifest bazel-bin/specs/schemas/schema_manifest.txt \
  --output typcast-schemas-v1.0.0.tar.gz
```

The command keeps the content of every file as it is, including the identity
of the release tag that the publisher wrote. The release attaches the archive
and its SHA-256 checksum to the GitHub Release.

The release lane compares the archive of the published bundle with the archive
of the build. The two archives must be identical, so that the asset carries
exactly the files that the build produced and that the identity of every file
names the release tag.

```shell
bazel-bin/tools/publish/publish_schemas.exe compare-archives \
  --input bazel-bin/specs/schemas \
  --manifest bazel-bin/specs/schemas/schema_manifest.txt \
  --published specs/schemas
```

## Release gates

| Gate | Requirement |
|---|---|
| Preflight | The ref that triggered the lane is a tag, and the input of a manual dispatch names the same tag. |
| Build | `bazel build //...` passes on Windows and Linux. |
| Unit and contract tests | All pass. |
| Schema tests | Bundle and all `$ref` values validate. |
| Schema distribution | The tagged commit contains the complete published bundle under `specs/schemas/`. |
| Golden and parity tests | Python and TypeScript output match. |
| Compiler integration | Supported Typst version compiles all fixtures. |
| Install tests | Wheel and npm tarball work in clean environments. |
| Documentation | Docs gate passes. |
| Security | Secret scanning and dependency review pass. |
| License | `LICENSE` present in repository and packages. |
| Changelog | Entry exists and is reviewed. |
| Version | All manifests, all schema sources, and the tag agree. |
| Preparation | `//scripts:prepare_release` publishes the bundle and verifies the result. |
| Approval | Release environment approved by a maintainer. |

## Release process

1. Confirm the release scope and changelog.
2. Run the full test lane on Windows and Linux.
3. Build wheel, sdist, npm tarball, schema archive, SBOM, and checksums.
4. Run install tests against the built artifacts.
5. Verify the supported Typst version.
6. Prepare the release commit: run `//scripts:prepare_release`, which sets the
   release version and publishes the built bundle under `specs/schemas/` with
   the versioned raw URLs as the schema `$id` values.
7. Create a signed or annotated tag `vX.Y.Z` on that commit.
8. Push the tag.
9. Remove the generated published files from the development branch with
   `//scripts:prepare_release --clean`.
10. Approve the protected release environment.
11. Publish Python to PyPI.
12. Publish the npm package.
13. Create the GitHub Release.
14. Attach artifacts, checksums, SBOM, and license.
15. Verify the published artifacts by installing them again, and fetch every
    published schema from its versioned raw URL and compare it with the release
    bundle.
16. Announce the release and record known issues.

## The publishing lane

The lane `.github/workflows/release.yml` runs the gates and then publishes. The
jobs are:

| Job | Gate or action |
|---|---|
| `preflight` | The type of the ref and the identity of the manual dispatch. |
| `verify` | The version consistency, the repository checks, the build, and the test lane on Windows and Linux. |
| `schema` | The published bundle against the build, the archives against each other, and every published schema at its versioned raw URL. |
| `docs` | The documentation gate on the tagged commit. |
| `install` | The install tests of the wheel and of the npm package. |
| `package` | The build of the artifacts, the assembly of the assets, the checksums, and the bill of materials. |
| `publish-pypi` | The publication of the wheel and of the source distribution to PyPI. |
| `publish-npm` | The publication of the npm package to npm. |
| `release` | The GitHub Release with the artifacts, the checksums, the bill of materials, the license, and the changelog. |

Every job checks out the tagged commit, and the publishing jobs need the jobs
of the gates. The lane has no trigger for a pull request, so it never
publishes from a pull request. The publishing jobs use the protected
environment `release`, so a maintainer approves every publication.

### The identity of the release

The identity of the release is the ref that triggered the lane, and the input
of a manual dispatch names neither the checkout nor the identity nor the lock.
The `preflight` job proves that the ref is a tag and that the input of a
manual dispatch names the same tag, and every other job waits for it. A lane
that runs on a branch, or a manual dispatch whose input names another tag,
fails the preflight and verifies nothing and publishes nothing.

The preflight does not repeat the rules of the version. The version check of
the repository owns the format of the tag, and a change of that format is a
change of the publisher, the version check, and the contract of the schema.

The scripts of the lane read the context of the run through the environment of
their step, so no value of the context becomes a part of a command line.

The job that publishes to PyPI uses the trusted publishing of the registry with
the identity token of the workflow, so no secret of the repository is needed.
The job that publishes to npm writes the token of the environment into the
configuration of the client and publishes the archive with the provenance of
the registry, which needs the identity token of the workflow as well. The
secret `NPM_TOKEN` of the environment is not configured yet, so the
publication to npm is not ready to run.

The release job attaches the schema archive of the published bundle, the
checksums of every artifact, and the bill of materials. A pre-release is
marked as such, so that it is not the latest release.

The lane writes the assets to the directory `release`: the wheel and the source
distribution to the directory `release/python`, the npm package to the
directory `release/npm`, and the archive of the schema bundle, the checksums,
the bill of materials, the license, and the changelog to the directory
`release` itself. The publisher of PyPI reads the directory `release/python`
and the publisher of npm reads the directory `release/npm`, so that no artifact
reaches the wrong registry. The name of every asset in the checksums is its
file name, so that the file of the checksums names the asset of the GitHub
Release.

## Publishing security

- Prefer PyPI trusted publishing with OIDC.
- Prefer npm trusted publishing or provenance where available.
- Use environment secrets only when OIDC is unavailable.
- Never store registry tokens in the repository.
- Release jobs use least privilege.
- Release jobs use a concurrency lock.
- Release jobs do not run on pull requests.
- Build artifacts from the tagged commit only.
- Do not publish from a dirty working tree.
- Do not publish if any gate fails.

## Checksums and SBOM

- Generate SHA-256 checksums for every release artifact.
- Publish `SHA256SUMS` as a release asset.
- Generate an SBOM in CycloneDX 1.6 JSON.
- Include direct and transitive dependencies where tooling allows.
- Record the Typst version used for verification.
- Record the Bazel version and lockfile hash.
- Artifact signing and SLSA provenance are Post-MVP.

The builder of the artifacts writes the checksums and the bill of materials.

```shell
bazel-bin/tools/packaging/build_package checksums \
  --artifact "typcast-1.0.0-py3-none-any.whl=release/python/typcast-1.0.0-py3-none-any.whl" \
  --artifact "typcast-1.0.0.tar.gz=release/python/typcast-1.0.0.tar.gz" \
  --artifact "typcast-1.0.0.tgz=release/npm/typcast-1.0.0.tgz" \
  --output release/SHA256SUMS
bazel-bin/tools/packaging/build_package sbom \
  --version 1.0.0 \
  --output release/sbom.cyclonedx.json
```

The file of the checksums follows the format of the `sha256sum` tool: the
hash, two spaces, and the name of the file. The bill of materials names the
two packages and no other component, because the packages have no runtime
dependency. The identifier of the bill of materials is derived from the name
and the version of the release, so two builds of the same release carry the
same bill of materials.

## Pre-release and stable release

The rules of the pre-release form below are the rules of the release model.
They are not implemented yet: the tooling of the repository accepts only the
stable form `vX.Y.Z`, so a pre-release cannot be published today. The release
lane and this document keep the rules of the model without a second copy of
the pattern of the tag, and the change that implements the form is a separate
change.

Pre-release:

- Version `1.0.0-alpha.N` or `1.0.0-beta.N`.
- Published to PyPI and npm with a pre-release tag.
- Not marked as latest.
- Used to validate installation and compiler behavior.
- Does not satisfy the `1.0.0` gate.
- Blocked today: the version check, the publisher of the schemas, the contract
  test of the schemas, and the documentation gate accept only `vX.Y.Z`.

Stable `1.0.0`:

- All gates pass.
- Documentation is complete for the MVP scope.
- No open blocker defects.
- Supported Typst range is verified.
- Package names are final.
- License and security policy are present.

## Rollback and yank

- PyPI releases can be yanked, not deleted, when a critical defect is found.
- npm versions can be deprecated; unpublishing is avoided.
- GitHub Releases can be edited or marked as pre-release.
- A rollback release uses a new patch version.
- A security advisory is published when appropriate.
- Users are notified through release notes and the security policy.

## Current state

| Item | Current |
|---|---|
| Python version | `0.1.0`. |
| npm version | `0.1.0`. |
| npm name | `typcast`. The repository checks reject a different name. |
| npm private | Removed. The repository checks reject a private package. |
| Schema contract version | `1.0.0`. The publisher replaces it with the release tag. |
| Packaging targets | `//packages/python:wheel`, `//packages/python:sdist`, and `//packages/typescript:npm_package`. The builder is `//tools/packaging:build_package`, and the artifacts are deterministic. |
| Release workflow | `.github/workflows/release.yml` proves the identity of the release, verifies the release, installs the artifacts, publishes them to PyPI and to npm, and creates the GitHub Release. The publishing jobs use the protected environment `release`. |
| Version check | `//scripts:check_version` compares the manifests, the contract version of every schema source, and the changelog with the tag. |
| Release preparation | `//scripts:prepare_release` sets the release version, publishes the bundle, and verifies the result. The command is ready; no release has run. |
| Changelog | `CHANGELOG.md` present at the repository root. It has no released entry yet. |
| Pre-release tags | Not supported yet. The version check, the publisher of the schemas, the contract test of the schemas, and the documentation gate accept only `vX.Y.Z`, so a tag such as `v1.0.0-alpha.1` is refused. The support of the form is a separate change. |
| License | `LICENSE` present at the repository root and copied into both packages. The repository checks reject a copy that differs. |
| Security policy | `SECURITY.md` present at the repository root. |
| Tag | None. |
| Schema archive | `//specs/schemas:archive` builds a deterministic gzip tarball of the bundle. The release asset is produced by the same code from the published bundle. |
| Published schema bundle | None. The publisher and the preparation command exist, but no release commit exists yet. |
| Schema domain | None. The MVP does not require a dedicated schema domain. |
| SBOM | The builder writes a CycloneDX 1.6 JSON bill of materials. No release asset exists yet, because no release has run. |

## Requirements

| ID | Requirement | Status | Verification |
|---|---|---|---|
| REL-001 | Python, npm, and schema versions MUST be lockstep. | CONFIRMED | Version check. |
| REL-002 | Release tags MUST use `vX.Y.Z`. | CONFIRMED | Tag check. |
| REL-003 | The first stable release MUST be `1.0.0`. | CONFIRMED | Release review. |
| REL-004 | Pre-releases MUST use `-alpha.N` or `-beta.N`. | CONFIRMED | Tag check. The tooling of the repository accepts only the stable form of the tag today, so the form is a rule of the model and not yet a rule that the tooling enforces. |
| REL-005 | The release MUST produce a wheel and sdist. | IMPLEMENTED | `//packages/python:wheel` and `//packages/python:sdist`; the archive cases of `//tools/packaging/tests:packaging_tests`. |
| REL-006 | The release MUST produce an npm tarball. | IMPLEMENTED | `//packages/typescript:npm_package`; the package cases of `//tools/packaging/tests:packaging_tests`. |
| REL-007 | The release MUST produce a schema archive as a gzip-compressed tarball whose bytes are identical on every platform. | CONFIRMED | Artifact check. |
| REL-008 | The release MUST publish SHA-256 checksums. | IMPLEMENTED | `//tools/packaging:build_package checksums`; the checksum case of `//tools/packaging/tests:packaging_tests`, and the `package` job of the release lane writes `SHA256SUMS`. |
| REL-009 | The release MUST publish an SBOM. | IMPLEMENTED | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`, and the `package` job of the release lane writes the bill of materials. |
| REL-010 | The release MUST include `LICENSE`. | IMPLEMENTED | Every artifact carries the license; `//scripts:repository_checks` rejects a copy of the license that differs from the file of the root. |
| REL-011 | The release MUST include a changelog entry. | CONFIRMED | Release check. |
| REL-012 | The release MUST verify all package versions and the tag. | IMPLEMENTED | `//scripts:check_version`; the release lane checks out the tag and runs the check. |
| REL-013 | The release MUST run install tests before publishing. | IMPLEMENTED | The `install` job of the release lane runs `//tests/packaging:python_install_test` and `//tests/packaging:npm_install_test`, and the publishing jobs need that job. |
| REL-014 | The release MUST use OIDC or environment secrets. | IMPLEMENTED | The `publish-pypi` job uses the trusted publishing of the registry with the identity token of the workflow, and the `publish-npm` job uses the token of the environment with the provenance of the registry. |
| REL-015 | The release MUST use a protected environment. | IMPLEMENTED | The publishing jobs of the release lane use the environment `release`. |
| REL-016 | The release MUST NOT publish from a pull request. | IMPLEMENTED | The release lane has no trigger for a pull request. |
| REL-017 | The release MUST build from the tagged commit. | IMPLEMENTED | Every job of the release lane checks out the tagged commit. |
| REL-018 | The release MUST NOT publish when a gate fails. | IMPLEMENTED | The publishing jobs need the jobs of the gates, so a failed gate publishes nothing. |
| REL-019 | The npm package name MUST be `typcast`. | CONFIRMED | Manifest check. |
| REL-020 | The npm package MUST not be private. | IMPLEMENTED | The flag `private` is removed from `packages/typescript/package.json`, and `//scripts:repository_checks` rejects a private package. |
| REL-021 | The Python package name MUST be `typcast`. | CONFIRMED | Manifest check. |
| REL-022 | The Python package MUST declare Apache-2.0. | IMPLEMENTED | `packages/python/pyproject.toml` declares the license, the metadata of the wheel carries `License-Expression: Apache-2.0`, and `//scripts:repository_checks` reads the manifest. |
| REL-023 | The npm package MUST declare Apache-2.0. | IMPLEMENTED | `packages/typescript/package.json` declares the license, the npm package carries the license file, and `//scripts:repository_checks` reads the manifest. |
| REL-024 | The release MUST record the Typst version used for verification. | CONFIRMED | Release notes. |
| REL-025 | Rollback MUST use a new patch release, not deletion. | CONFIRMED | Process review. |
| REL-026 | Artifact signing and SLSA provenance MUST be Post-MVP. | DEFERRED | Scope review. |
| REL-027 | The artifact target names MUST be `//packages/python:wheel`, `//packages/python:sdist`, `//packages/typescript:npm_package`, and `//specs/schemas:archive`. | IMPLEMENTED | The four targets exist; `bazel build //...` builds every one of them. |
| REL-028 | The SBOM MUST be generated in CycloneDX 1.6 JSON and attached to the release. | IMPLEMENTED | `//tools/packaging:build_package sbom` writes the document, and the `release` job of the release lane attaches it. |
| REL-029 | The canonical schema reference MUST be the versioned raw URL `https://raw.githubusercontent.com/zuudevs/typcast/<VERSION>/specs/schemas/<SCHEMA_FILE>`, where `<VERSION>` is the release tag; the MVP MUST NOT require a dedicated schema domain or hosting infrastructure. | CONFIRMED | Release check. |
| REL-030 | The tagged release commit MUST contain the complete published schema bundle under `specs/schemas/`, so that every schema file is retrievable at its versioned raw URL. | CONFIRMED | The preparation command publishes the bundle; the release lane checks the tagged commit. |
| REL-031 | A published release tag MUST NOT be moved, reused, or deleted; a schema correction MUST ship in a new release tag. | CONFIRMED | Release check. |
| REL-032 | The publisher MUST set the `$id` of every published schema to the versioned raw URL of the release tag, MUST publish exactly the files of the bundle, and MUST reject a version that is not a release tag. | IMPLEMENTED | `//tools/publish:publish_schemas`; `//tools/publish/tests:publish_tests`. |
| REL-033 | The release MUST compare the version of every manifest, the contract version of every schema source, and the changelog with the tag, and MUST fail when one of them differs. | IMPLEMENTED | `//scripts:check_version`; `//scripts/tests:version_tests`; 15 cases. |
| REL-034 | The release MUST verify that every published schema resolves at its versioned raw URL and serves the content of the tagged commit. | IMPLEMENTED | `publish_schemas verify`; `//tools/publish/tests:publish_tests`. |
| REL-035 | The release MUST attach the schema archive of the published bundle as a GitHub Release asset, and the archive MUST be byte-identical on every platform. | IMPLEMENTED | The archive is deterministic and the release lane compares the archives; the `release` job attaches the asset. |
| REL-036 | The release preparation MUST be a repository command that sets the release version in every manifest and in every schema source, publishes the built bundle under `specs/schemas/`, verifies the version consistency, the published bundle, and the archive, and removes the generated published files from the development branch. | IMPLEMENTED | `//scripts:prepare_release`; `//scripts/tests:release_tests`; 20 cases. The rehearsal `//scripts/tests:release_flow_tests` runs the path with the files of the repository and the bundle of the build. |
| REL-037 | The artifacts of the release MUST be deterministic: the member order, the member metadata, and the compression header MUST be fixed, so that two builds of the same sources produce the same bytes. | IMPLEMENTED | `//tools/packaging:build_package`; the archive cases of `//tools/packaging/tests:packaging_tests` compare two archives byte for byte. |
| REL-038 | The release MUST install the wheel in a clean virtual environment and the npm package in a clean directory, and MUST run a consumer against both before it publishes. | IMPLEMENTED | `//tests/packaging:python_install_test` and `//tests/packaging:npm_install_test`; the consumer checks the version, the location, the license, and the emitter. |
| REL-039 | The release MUST publish the wheel and the source distribution to PyPI and the npm package to npm, and the publishing jobs MUST use the protected environment `release` and an identity token or a token of the environment. | IMPLEMENTED | The `publish-pypi` and `publish-npm` jobs of the release lane. |
| REL-040 | The GitHub Release MUST carry the artifacts, the checksums, the bill of materials, the license, and the changelog. | IMPLEMENTED | The `release` job of the release lane attaches every asset. |
| REL-041 | The release lane MUST prove before any other job runs that the ref that triggered it is a tag, and a manual dispatch MUST name the same tag as that ref. | IMPLEMENTED | The `preflight` job of `.github/workflows/release.yml`; the repository gate rejects a release workflow whose preflight does not. |
| REL-042 | The identity of the release, the source of every checkout, and the concurrency lock MUST come from the ref that triggered the release lane, and the manual input MUST name none of them. | IMPLEMENTED | `RELEASE_TAG` is the name of the ref, every checkout reads the ref, the concurrency group names the ref; the repository gate rejects a release workflow that breaks the rules. |
| REL-043 | The scripts of the release lane MUST NOT hold a context expression, and the context of the run MUST reach a script through the environment of its step. | IMPLEMENTED | The scripts of `.github/workflows/release.yml`; the repository gate rejects a release workflow with a context expression in a script. |
| REL-044 | Every job of the release lane MUST wait for the preflight, and every publishing job MUST wait for every gate of the lane. | IMPLEMENTED | The `needs` of the jobs of `.github/workflows/release.yml`; the repository gate rejects a release workflow whose graph breaks the rules. |
| REL-045 | The documentation gate MUST run on the release lane, and the packaging job MUST wait for it. | IMPLEMENTED | The `docs` job of `.github/workflows/release.yml` runs `bazel test //scripts:docs_checks`, and the `package` job waits for it. |
| REL-046 | The repository gate MUST reject a release workflow that breaks `REL-041` to `REL-045`, and it MUST keep the rules that apply to the pull request workflows. | IMPLEMENTED | `scripts/validate_docs.py`; `//scripts/tests:docs_tests`; the release workflow cases and the pull request workflow cases of the gate. |

## Open questions

- Is the first public release an alpha, a beta, or `1.0.0` directly? The
  tooling of the repository accepts only the stable form of the tag today, so
  an alpha or a beta needs the change of the version check, the publisher, the
  contract of the schema, and the rules of the two registries.
- Which tool generates the CycloneDX SBOM?
- Is npm trusted publishing available for the account?
- What is the exact support window for old minor versions?

## Related documents

- [Compatibility](../specifications/compatibility.md)
- [Schema contract](../specifications/schema.md)
- [CI/CD](ci-cd.md)
- [Security](security.md)
- [Build](build.md)
- [ADR-0007](../decisions/ADR-0007-lockstep-semver.md)
- [ADR-0010](../decisions/ADR-0010-distribution-and-package-identity.md)
- [ADR-0022](../decisions/ADR-0022-release-artifacts-schema-distribution-and-response-policy.md)
- [ADR-0023](../decisions/ADR-0023-schema-bundle-validation.md)
