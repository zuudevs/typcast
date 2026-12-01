# ADR-0031: The packaging and the publication of the SDK packages

Status: Accepted
Date: 2026-11-28
Supersedes: none
Superseded by: none

## Context

The two SDKs could build a document, validate it, emit its Typst source,
resolve its assets, and compile it into a PDF, but no consumer could install
them. The repository carried the source of the SDKs, the manifests of the two
packages, and a release lane that verified a release without publishing
anything. The release specification named the artifacts, the metadata, and the
gates, but no artifact existed and no job published one.

The decisions of the packaging were open, and each of them changes the result
of a publication:

- The build system of the artifacts: the build of the repository, a build
  backend of the Python packaging authority, or the client of npm.
- The source of the metadata: the manifest of the package, a second manifest
  of the build, or the code of the builder.
- The place of the license: the root of the repository only, or a copy in
  every package.
- The form of the install test: an extraction of the archive, an installation
  into a directory, or an installation into a clean environment.
- The authentication of the publication: a token of the environment, or the
  trusted publishing of the registry with an identity token of the workflow.

The repository builds with Bazel and pins no build backend and no package
manager of the Python packaging authority, and the release lane must build
the artifacts of the tagged commit on a runner that has no Python package of
the repository.

## Decision

Build the three artifacts of the release with the build of the repository, and
publish them from the release lane.

- The artifacts are the wheel of the Python SDK, the source distribution of the
  Python SDK, and the npm package of the TypeScript SDK. The targets are
  `//packages/python:wheel`, `//packages/python:sdist`, and
  `//packages/typescript:npm_package`. The rules are in
  `bazel/packaging.bzl`.
- The builder of the artifacts is `//tools/packaging:build_package`, a tool
  that uses the standard library of Python only. The build needs no third-party
  build backend, no package manager, and no network access.
- The artifacts are deterministic. The member order is the sorted order of the
  names, the member metadata is fixed, the gzip header of a tarball carries no
  modification time, and the modification time and the system of every member
  of a zip file are fixed. Two builds of the same sources produce the same
  bytes, so the checksum of an artifact is the same on every platform.
- The manifest of every package is the single source of truth of its metadata.
  The manifest of the Python SDK declares the readme, the license, the files
  of the license, the authors, the maintainers, the addresses of the project,
  and the classifiers. The manifest of the npm SDK declares the license, the
  map of the exports with the types, the `main`, the `module`, the `types`,
  the `files`, the addresses of the project, the runtime of Node.js, and the
  flag `sideEffects`. The flag `private` is removed, because the registry
  refuses a private package.
- The license of the repository is the license of the packages. Every package
  carries a copy of the file `LICENSE`, because the manifest of the Python
  package names the file of the license with a path that is relative to the
  package, and the source distribution must be installable on its own. The
  repository gate rejects a copy that differs from the file of the root.
- The wheel holds the package, the metadata of the distribution, the metadata
  of the wheel, the license, and the record of the files. The source
  distribution holds the manifest, the readme, the license, the metadata of
  the distribution, and the sources of the package in the layout of the
  repository. The npm package holds the manifest without the flag `private`,
  the readme, the license, and the compiled files with their type
  declarations.
- The install tests install the wheel in a clean virtual environment and the
  npm package in a clean directory, and they run a consumer against both. The
  consumer imports the package, checks its version, and builds a document and
  emits its Typst source. The tests need no network access.
- The release lane publishes. It builds the artifacts, installs them, writes
  the checksums of every artifact and the bill of materials in CycloneDX 1.6
  JSON, publishes the Python package to PyPI with the trusted publishing of
  the registry, publishes the npm package to npm with the token of the
  environment and the provenance of the registry, and creates the GitHub
  Release with the artifacts, the checksums, the bill of materials, the
  license, and the changelog.
- The publishing jobs use the protected environment `release`, so a maintainer
  approves every publication. The lane has no trigger for a pull request, so
  it never publishes from a pull request. The publishing jobs need the gates,
  so a lane that fails a gate publishes nothing. The lane checks out the
  tagged commit, so every artifact comes from the tagged commit.
- The bill of materials names the two packages and no other component, because
  the packages have no runtime dependency.

## Consequences

- A consumer installs the SDK with `pip install typcast` or with
  `npm install typcast`, and the package carries the contract, the compiled
  files, the type declarations, and the license.
- The build of the repository produces the artifacts, so a broken artifact
  fails `bazel build //...` and the pull request lane, and not only the
  release lane.
- The artifacts are deterministic, so the checksum of an artifact is the same
  on every platform, and the release lane can compare the bytes of an asset
  with the bytes of the build.
- The build needs no third-party build backend and no network access, so the
  artifacts can be built on a runner that has no package of the repository and
  the build cache stays valid.
- The metadata of a package lives in the manifest of the package, so the
  wheel, the source distribution, and the npm package never disagree about
  the name, the version, or the license of the package.
- The license exists in three copies. The repository gate keeps the copies
  equal to the file of the root, and a change of the license needs three
  changes.
- The install tests need the client of pip and the client of npm. The test of
  the wheel creates a virtual environment, and the test of the npm package
  installs the archive with the client of npm. Both tests run without a
  network access, and both run in the pull request lane.
- The publication of the Python package needs a trusted publisher on PyPI, and
  the publication of the npm package needs a token of the environment. The
  maintainer configures the publisher and the token once, and the lane then
  publishes with them.
- The lane publishes to two registries and creates a GitHub Release, so a
  failure in the middle leaves the packages of one registry published and the
  packages of the other registry unpublished. A rollback follows the rule of
  the release specification: a new patch release, never a deletion.

## Alternatives considered

| Alternative | Reason rejected |
|---|---|
| A build backend of the Python packaging authority | The backend is a third-party dependency that the repository must pin, and it needs a network access to run in an isolated environment. It would also build only the Python artifacts, so the release would have two build systems and two sets of rules. |
| The client of npm builds the npm package | The client needs a network access for the update notifier and for the audit, and its archive carries the modification time of every file, so two builds of the same sources produce different bytes. |
| The metadata lives in the code of the builder | The manifest of a package is the document that a registry and an installer read. A second source of the metadata would drift from it. |
| The license stays at the root of the repository only | The manifest of the Python package names the file of the license with a path that is relative to the package, and the source distribution and the npm package must carry the license themselves. |
| The install test extracts the archive | An extraction proves that the archive holds the files, and not that an installer accepts the package. The install test installs the package and runs a consumer against the installation. |
| The publication uses a token of the environment for PyPI | The trusted publishing of the registry needs no secret in the repository and proves the identity of the workflow. The token remains the fallback for the case that the registry has no trusted publisher. |

## References

- `docs/development/release.md`
- `docs/development/build.md`
- `docs/development/testing.md`
- `docs/specifications/sdk-api.md`
- `REL-005`, `REL-006`, `REL-008`, `REL-009`, `REL-010`, `REL-013`, `REL-014`,
  `REL-015`, `REL-016`, `REL-017`, `REL-018`, `REL-020`, `REL-022`, `REL-023`,
  `REL-027`, `REL-028`, `REL-035`, `REL-037`, `REL-038`, `REL-039`, `REL-040`,
  `BUILD-014`, `BUILD-023`, `API-019`, `API-025`, `API-033`, `TEST-038`
- [ADR-0010](ADR-0010-distribution-and-package-identity.md)
- [ADR-0011](ADR-0011-apache-license.md)
- [ADR-0016](ADR-0016-esm-only-npm-package.md)
- [ADR-0022](ADR-0022-release-artifacts-schema-distribution-and-response-policy.md)
