# CI/CD

Status: PROPOSED
Scope: Normative
Last updated: 2026-12-01

## Purpose

This document defines the CI/CD workflows for pull requests, main integration,
and release. The MVP uses three separate workflows so that publishing
credentials are never available to pull request code.

The three workflow files exist. They build, test, and check the repository, and
the release lane verifies the release, installs the artifacts, publishes them
to PyPI and to npm, and creates the GitHub Release.

## Workflow overview

| Workflow | Trigger | Purpose | Permissions |
|---|---|---|---|
| PR validation | `pull_request` | Build, fast tests, docs, security checks. | `contents: read` |
| Main integration | `push` to `main` | Full tests, compiler integration, install tests, matrix. | `contents: read` |
| Release | Tag `v*`, manual with the same tag | Verify, package, publish, attach release assets. | `contents: write`, `id-token: write` |

```mermaid
flowchart TD
  PR["Pull request"] --> PV["PR validation"]
  PV --> B["Build"]
  PV --> F["Fast tests"]
  PV --> D["Docs gate"]
  PV --> R["Repository checks"]
  PV --> L["Link check"]
  PV --> DR["Dependency review"]
  PV --> S["Security checks"]
  M["Push to main"] --> MI["Main integration"]
  MI --> FT["Full tests"]
  MI --> CI["Compiler integration"]
  MI --> IT["Install tests"]
  MI --> MX["Compatibility matrix"]
  T["Tag v*"] --> R["Release"]
  R --> V["Version and gate verification"]
  V --> P["Build packages"]
  P --> PUB["Publish PyPI and npm"]
  PUB --> GH["GitHub Release assets"]
```

## Implemented workflows

| File | Trigger | Jobs |
|---|---|---|
| `.github/workflows/pr.yml` | `pull_request` on `main`, manual | `Build`, `Test`, `Clean build`, `Documentation gate`, `Repository checks`, `Link check`, `Dependency review` |
| `.github/workflows/main.yml` | `push` to `main`, manual | The same six jobs |
| `.github/workflows/release.yml` | `push` of a `v*` tag, manual on the same tag | `Preflight`, `Verify`, `Published schema bundle`, `Documentation gate`, `Install test`, `Package`, `Publish to PyPI`, `Publish to npm`, `Create the GitHub Release` |

Every job installs Bazelisk and reads the Bazel version from `.bazelversion`.
The `Build` and `Test` jobs run on `windows-latest` and `ubuntu-latest`. The
`Clean build` job runs on Linux with every cache disabled, so it proves that
the build does not depend on a warm cache or on an untracked file. The
`Documentation gate` job runs `bazel test //scripts:docs_checks` on its own,
so that a reviewer sees the documentation result as a check of its own. The
`Repository checks` job runs `bazel run //scripts:repository_checks`, which
reads the source tree of the checkout, so it reports the dependency, package,
toolchain, decision, and artifact rules of the repository. The `Link check`
job runs `bazel run //scripts:check_links`; it needs the network and reports
warnings only, so it never blocks a merge. The `Dependency review` job runs
`actions/dependency-review-action` against the dependency graph of the
repository; it needs the graph of the repository and reports the
vulnerabilities that the pull request introduces.

The release lane proves the identity of the release before it does any work. The
`Preflight` job reads the type of the ref and the name of the ref, and it
compares the input of a manual dispatch with the name of the ref. The lane
runs only on a tag, a manual dispatch must name the same tag as the ref that
triggered the lane, and a lane that runs on a branch or with a mismatched
input verifies nothing and publishes nothing.

The identity of the release is the ref that triggered the lane, and the manual
input names neither the checkout nor the identity nor the lock. Every job
checks out the ref that triggered the lane, and the scripts read the context
of the run through the environment of their step, so no context expression
becomes a part of a command line.

The release lane checks the version consistency of the manifests and the tag,
it builds and tests the tagged commit, it runs the documentation gate on the
tagged commit, it compares the published schema bundle of the tagged commit
with the build, and it fetches every published schema from its versioned raw
URL. It then installs the artifacts in clean environments, publishes them to
PyPI and to npm, and creates the GitHub Release. The publishing jobs use the
protected environment `release`, and the lane has no trigger for a pull
request.

The actions are pinned to commit SHAs, and the repository gate rejects a
workflow that uses a tag or a branch. The repository gate also rejects a
release workflow that breaks the rules of the release lane: a lane without a
preflight, a preflight that accepts a ref that is not a tag or that ignores
the manual input, a checkout that reads another ref, a script that holds a
context expression, a job that does not wait for the preflight, a publishing
job that does not wait for a gate, a publishing job without the environment
`release`, and a release lane without the documentation gate.

## PR validation

Triggers:

- `pull_request` to `main`.
- No secrets.
- No publishing.

Jobs:

1. Checkout with full history only if needed for version checks.
2. Set up Bazelisk and cache.
3. `bazel build //...`.
4. `bazel test //...` for the fast lane.
5. Schema validation: `bazel test //specs/schemas:schema_tests`.
6. Contract and golden tests.
7. Cross-language parity tests.
8. Repository checks: `bazel test //scripts:docs_checks`.
9. Repository structure checks: `bazel run //scripts:repository_checks`.
10. Dependency review of the pull request.
11. Dependency and secret scanning where available.

Steps 5 to 7 have no target yet, and step 11 is a repository setting. The
workflow runs the steps that have a target today.

Permissions:

```yaml
permissions:
  contents: read
```

The workflow must not use `pull_request_target` for code execution.

## Main integration

Triggers:

- `push` to `main`.
- Manual dispatch for diagnostics.

Jobs:

1. Full test lane on Windows and Linux.
2. Compiler integration with the supported Typst version.
3. Install and consumer tests from wheel and npm tarball.
4. Compatibility matrix for Python and Node.
5. Benchmark job on the main lane.
6. Documentation gate for all documents.
7. Repository structure checks.
8. Cache warm for the next run.

Permissions:

```yaml
permissions:
  contents: read
```

Main integration does not publish.

## Release

Triggers:

- Tag `v*`.
- Manual dispatch on a tag, where the input `version` names the same tag.
- Manual approval through a protected environment.

Preconditions:

- The ref that triggered the lane is a tag.
- The input of a manual dispatch names the tag of the ref.
- Tag matches the package versions.
- Tag matches the schema version.
- Changelog contains the release.
- All tests pass.
- Documentation gate passes.
- Repository structure checks pass.
- Security checks pass.
- Artifacts are built from the tagged commit.
- The tagged commit contains the complete published schema bundle under
  `specs/schemas/`.

Jobs:

1. Preflight: prove that the ref is a tag and that the manual input names the
   same tag. Every other job waits for it.
2. Verify version consistency across `MODULE.bazel`, the root `package.json`,
   `pyproject.toml`, `packages/typescript/package.json`, and the tag.
3. Run the repository structure checks against the tagged commit.
4. Build wheel, sdist, npm tarball, schema archive, checksums, and SBOM.
5. Compare the published schema bundle in the tagged commit with the built
   bundle.
6. Run the documentation gate against the tagged commit.
7. Run install tests against the built artifacts.
8. Publish Python to PyPI.
9. Publish npm package.
10. Create or update the GitHub Release.
11. Attach artifacts and checksums.
12. Fetch every published schema from its versioned raw URL and compare it with
    the release bundle.
13. Record the Typst version used for verification.

The workflow declares the permissions of every job. The jobs of the gates read
the repository, the jobs that publish to a registry need the identity token of
the workflow, and the job that creates the GitHub Release needs the write
access to the contents of the repository.

```yaml
permissions:
  contents: write
  id-token: write
```

Publishing credentials:

- Prefer PyPI trusted publishing with OIDC.
- Prefer npm trusted publishing where available.
- If a token is required, store it in an environment secret, never in the
  repository.
- The release environment requires manual approval.
- The release job uses a concurrency lock to prevent duplicate publishes.

The lane publishes to PyPI with the trusted publishing of the registry and the
identity token of the workflow, so it needs no secret of the repository. The
lane publishes to npm with the token of the environment `release` and with the
provenance of the registry, which needs the identity token of the workflow as
well. The secret `NPM_TOKEN` of the environment is not configured yet, so the
publication to npm is not ready to run.

## Caching

Bazel cache:

- Separate cache per operating system.
- Key includes the Bazel version, `MODULE.bazel.lock`, and build files.
- Restore keys are scoped to the OS and Bazel version.
- Cache is not shared between pull requests from forks and trusted branches.
- Cache contents are never treated as trusted build outputs.

The workflows use `bazel-contrib/setup-bazel`, which caches the Bazelisk
downloads, the repository cache, the external repositories, and the action
outputs. The cache key holds the operating system, the architecture, the Bazel
version, the lockfile, and the build files. The pull request lane restores the
cache but does not save it, so a fork pull request cannot fill the cache of the
trusted branches. The main lane saves it.

Other caches:

- Python package cache for install tests.
- npm cache for consumer tests.
- No cache for compiler output.

## Matrix

| Dimension | PR fast lane | Main full lane | Release |
|---|---|---|---|
| OS | Windows, Linux | Windows, Linux | Windows, Linux |
| Python | 3.11, 3.14 | 3.11, 3.12, 3.13, 3.14 | 3.11 to 3.14 |
| Node | 22 | 22, 24 | 22, 24 |
| Typst | Optional | 0.15.1 | 0.15.1 |
| Compiler tests | If available | Required | Required |
| Install tests | No | Required | Required |
| Clean-checkout build | No | Required | Required |

The matrix is `CONFIRMED`. The pull request lane keeps the minimum and newest
Python versions to control runtime. The full lane covers every supported
Python and Node version. The release lane repeats the full lane against the
built artifacts.

The workflows run the operating system dimension today. The Python, Node.js,
and Typst dimensions become active when the SDK, the compiler adapter, and the
install tests exist, because the current tests run with the hermetic toolchain
of the repository and need no runtime of the runner.

The clean-checkout build job checks out the repository without any Bazel cache
and runs `bazel build //...` to prove the build does not depend on a warm
cache or on untracked files.

## Artifacts

| Artifact | Retention | Purpose |
|---|---|---|
| Test reports | 14 days | Debugging failed runs. |
| Benchmark JSON | 90 days | Trend comparison. |
| Wheel and sdist | 14 days in CI, permanent in release | Install tests and release. |
| npm tarball | 14 days in CI, permanent in release | Install tests and release. |
| Schema archive | 14 days in CI, permanent in release | Contract distribution. |
| SBOM | Permanent in release | Supply-chain record. |
| Checksums | Permanent in release | Verification. |

## Concurrency

- PR workflows cancel superseded runs for the same pull request.
- Main workflows do not cancel an in-progress release.
- Release workflows use a single concurrency group per ref that triggered them,
  so a manual dispatch on a tag shares the group of the push of that tag.
- Release workflows do not run in parallel for the same version.

## Security

- PR workflows have read-only permissions.
- Release workflows use least privilege.
- The release lane runs only on a tag, and a manual dispatch must name the same
  tag as the ref that triggered the lane.
- The scripts of the release lane hold no context expression, so no value of
  the context becomes a part of a command line.
- Every checkout of the release lane reads the ref that triggered the lane.
- Every job of the release lane waits for the preflight, and every publishing
  job waits for every gate.
- The publishing jobs use the protected environment `release`.
- Secrets are not printed.
- Logs do not include document content or asset contents.
- Fork pull requests do not receive secrets.
- Third-party actions are pinned to commit SHAs.
- Dependency review runs on pull requests where available.
- Secret scanning and push protection are enabled on the repository.
- Dependabot opens a pull request for an update of a dependency manifest, and
  the security updates of Dependabot are enabled in the settings of the
  repository.

## Current state

| Item | Current |
|---|---|
| Workflows | Three: `.github/workflows/pr.yml`, `main.yml`, and `release.yml`. |
| Pull request checks | `Build`, `Test`, `Clean build`, `Documentation gate`, `Repository checks`, `Link check`, and `Dependency review`. The first four run on Windows and Linux; the repository checks, the link check, and the dependency review run on Linux. |
| Cache | Bazel cache per operating system, keyed by version, lockfile, and build files. |
| Matrix | The operating system dimension. The runtime dimensions wait for the SDK. |
| Action pinning | Every action is pinned to a commit SHA. The repository gate enforces it. |
| Release lane | Proves the identity of the release, verifies the version, the tagged build, the published bundle, the archive of the published bundle, the documentation, and the raw URLs. It installs the artifacts, publishes them to PyPI and to npm, and creates the GitHub Release. |
| Release environment | The environment `release` exists with a branch policy. It names no required reviewer yet, so the approval is not enforced. The publishing jobs use the environment. |
| Release identity | The identity of the release is the ref that triggered the lane. The preflight proves that the ref is a tag and that the manual input names the same tag. |
| Trusted publishing | The publication to PyPI uses the trusted publishing of the registry with the identity token of the workflow. The publication to npm uses the token of the environment with the provenance of the registry. The secret `NPM_TOKEN` of the environment is not configured yet. |
| Required checks | The eight checks of the pull request lane. The branch protection of `main` requires them. The link check runs as well, but it reports warnings only and is not required. |
| Published schema bundle | None; the preparation command exists, but no release commit exists yet. |
| Dependency updates | Dependabot is enabled, and `.github/dependabot.yml` covers every dependency manifest. The security updates are enabled in the settings of the repository. |

The first pull request run of the workflows passed on 2026-11-24: the build,
the test lane, the clean checkout build, and the documentation gate passed on
`windows-latest` and `ubuntu-latest`. The Linux run also proved that Bazel
starts with the current `.bazelrc`.

## Requirements

| ID | Requirement | Status | Verification |
|---|---|---|---|
| CI-001 | The repository MUST have PR validation, main integration, and release workflows. | IMPLEMENTED | `.github/workflows/pr.yml`, `.github/workflows/main.yml`, and `.github/workflows/release.yml`. |
| CI-002 | PR workflows MUST have read-only permissions. | IMPLEMENTED | `permissions: contents: read` in `pr.yml` and `main.yml`; the repository gate rejects write access in a pull request workflow. |
| CI-003 | PR workflows MUST NOT access publishing secrets. | IMPLEMENTED | No workflow reads a secret; the repository gate rejects a secret in a pull request workflow. |
| CI-004 | Main integration MUST run on every push to `main`. | IMPLEMENTED | `.github/workflows/main.yml`. |
| CI-005 | Release MUST run only on `v*` tags with manual approval. | CONFIRMED | The `Preflight` job of the release lane rejects a ref that is not a tag, and the repository gate rejects a release workflow without the preflight. The manual approval is a repository setting: the environment `release` exists with a branch policy, but it names no required reviewer yet. |
| CI-006 | Release MUST verify version consistency before publishing. | IMPLEMENTED | `//scripts:check_version` and the `verify` job of the release lane; the publishing jobs need that job. |
| CI-007 | Release MUST build artifacts from the tagged commit. | IMPLEMENTED | Every job of the release lane checks out the tagged commit, and the `package` job builds the artifacts from it. |
| CI-008 | Release MUST run install tests before publishing. | IMPLEMENTED | The `install` job of the release lane, and the `needs` of the publishing jobs. |
| CI-009 | Release MUST use OIDC or environment secrets, never repository secrets. | IMPLEMENTED | The `publish-pypi` job uses the identity token of the workflow with the trusted publishing of the registry, and the `publish-npm` job reads the token of the environment. |
| CI-010 | Bazel cache MUST be separated by OS. | IMPLEMENTED | The cache key of the workflows holds the operating system and the architecture. |
| CI-011 | Cache keys MUST include Bazel version and lockfile. | IMPLEMENTED | The cache key hashes `.bazelversion`, `MODULE.bazel.lock`, and the build files. |
| CI-012 | CI MUST run on Windows and Linux. | IMPLEMENTED | The build and test lanes run on `windows-latest` and `ubuntu-latest`; the first run passed on both. |
| CI-013 | Compiler integration MUST run on main and release. | CONFIRMED | Matrix review. |
| CI-014 | Documentation gate MUST run on PRs and main. | IMPLEMENTED | The `Documentation gate` job of `pr.yml` and `main.yml`. |
| CI-015 | Security checks MUST run on PRs where available. | IMPLEMENTED | The `Dependency review` job of `pr.yml` reviews the dependency graph of the pull request, and the secret scanning and the push protection are enabled in the settings of the repository. |
| CI-016 | Release MUST attach checksums and SBOM. | IMPLEMENTED | The `package` job of the release lane writes `SHA256SUMS` and the bill of materials, and the `release` job attaches them. |
| CI-017 | Release MUST use a concurrency lock. | IMPLEMENTED | The release workflow uses one concurrency group per ref that triggered it and does not cancel a run. |
| CI-018 | CI artifacts MUST have documented retention. | CONFIRMED | This document. |
| CI-019 | Third-party actions MUST be pinned. | IMPLEMENTED | Every action is pinned to a commit SHA; the repository gate rejects a tag or a branch. |
| CI-020 | CI MUST NOT publish from pull requests. | IMPLEMENTED | Only the release lane publishes, and it has no trigger for a pull request; the pull request workflow has read-only permissions. |
| CI-021 | CI MUST report test results and logs for failures. | IMPLEMENTED | The Bazel test lane prints the output of every failing test, through `test --test_output=errors` in `.bazelrc`. |
| CI-022 | CI MUST NOT print secrets or document content. | CONFIRMED | Review. |
| CI-023 | The release environment MUST require manual approval. | CONFIRMED | Environment settings. The workflow uses the environment `release`. The environment exists with a branch policy, but it names no required reviewer yet, so the approval is not enforced. |
| CI-024 | The CI matrix MUST cover Windows and Linux, Python 3.11 to 3.14, Node.js 22 and 24, and Typst 0.15.1, with the pull request lane limited to the minimum and newest Python versions. | CONFIRMED | Matrix review. |
| CI-025 | The workflow files MUST be added in a separate implementation change. | IMPLEMENTED | The three workflow files are in their own commits. |
| CI-026 | The release lane MUST verify that the tagged commit contains the complete published schema bundle and that every published schema resolves at its versioned raw URL. | IMPLEMENTED | The release lane runs `publish_schemas check`, `compare-archives`, and `publish_schemas verify`. The rehearsal `//scripts/tests:release_flow_tests` runs the path against the built bundle. |
| CI-027 | The pull request and main lanes MUST run the Bazel build and the test lane on Windows and Linux, MUST run the documentation gate, the repository structure checks, and the external link check, and the release lane MUST prove the identity of the release, MUST verify the version consistency, the tagged build, the published bundle, the archive of the published bundle, the documentation, and the versioned raw URLs. | IMPLEMENTED | The three workflow files; the first pull request run passed on 2026-11-24. |
| CI-029 | The pull request lane MUST review the dependencies of the pull request, and the action MUST be pinned to a commit SHA. | IMPLEMENTED | The `Dependency review` job of `pr.yml`; `actions/dependency-review-action` is pinned to a commit SHA. |
| CI-028 | The repository gate MUST reject an action that is not pinned to a commit SHA, a workflow without a permissions block, a pull request workflow with write access, a pull request workflow that reads a secret, and a workflow that uses `pull_request_target`. | IMPLEMENTED | `scripts/validate_docs.py`; `//scripts:docs_checks` checks three workflow files. |
| CI-030 | The release lane MUST prove that the ref that triggered it is a tag before any other job runs. | IMPLEMENTED | The `Preflight` job of `.github/workflows/release.yml` compares the type of the ref with `tag`; the repository gate rejects a release workflow whose preflight does not. |
| CI-031 | A manual dispatch of the release lane MUST name the same tag as the ref that triggered it, and an empty or a mismatched input MUST fail the lane before any verification. | IMPLEMENTED | The `Preflight` job compares the input of the dispatch with the name of the ref; the repository gate rejects a release workflow whose preflight does not. |
| CI-032 | The identity of the release and the source of every checkout of the release lane MUST come from the ref that triggered the lane. | IMPLEMENTED | `RELEASE_TAG` is the name of the ref and every checkout reads the ref; the repository gate rejects a release workflow whose identity or whose checkout reads the manual input. |
| CI-033 | The scripts of the release lane MUST NOT hold a context expression, and the context of the run MUST reach a script through the environment of its step. | IMPLEMENTED | The scripts of `.github/workflows/release.yml` read the environment of their step; the repository gate rejects a release workflow with a context expression in a script. |
| CI-034 | Every job of the release lane MUST wait for the preflight, and every publishing job MUST wait for every gate. | IMPLEMENTED | The `needs` of the jobs of `.github/workflows/release.yml`; the repository gate rejects a release workflow whose job does not wait for the preflight or whose publishing job does not wait for a gate. |
| CI-035 | The repository gate MUST reject a release workflow that breaks `CI-030` to `CI-034`, and it MUST keep the rules that apply to the pull request workflows. | IMPLEMENTED | `scripts/validate_docs.py`; `//scripts/tests:docs_tests`; the release workflow cases and the pull request workflow cases of the gate. |
| CI-036 | The documentation gate MUST run on the release lane, and the packaging job MUST wait for it. | IMPLEMENTED | The `Documentation gate` job of `.github/workflows/release.yml` runs `bazel test //scripts:docs_checks`, and the `package` job waits for it; the repository gate rejects a release lane without the gate. |

## Open questions

- Which maintainers approve the protected environment `release`? The
  environment exists with a branch policy, but it names no required reviewer
  yet, so the approval is not enforced.
- Is a self-hosted runner needed for stable benchmarks?
- Is npm trusted publishing available for the chosen account?
- Which dependency review and secret scanning settings are enabled on the
  repository?

## Related documents

- [Testing](testing.md)
- [Benchmarking](benchmarking.md)
- [Release](release.md)
- [Security](security.md)
- [Documentation](documentation.md)
- [ADR-0009](../decisions/ADR-0009-three-workflows-and-disk-cache.md)
- [ADR-0018](../decisions/ADR-0018-toolchain-and-ci-matrix.md)
- [ADR-0022](../decisions/ADR-0022-release-artifacts-schema-distribution-and-response-policy.md)
- [ADR-0031](../decisions/ADR-0031-packaging-and-publication.md)
