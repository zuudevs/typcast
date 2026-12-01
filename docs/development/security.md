# Security

Status: CONFIRMED / PROPOSED
Scope: Normative
Last updated: 2026-12-01

## Purpose

This document defines the MVP security baseline, threat model, and supply-chain
controls. Typcast processes documents, reads local assets, and invokes a local
compiler. It does not run a hosted service and does not bundle the compiler.

## Security principles

1. Treat document input as untrusted unless the application says otherwise.
2. Treat raw Typst as trusted code, not as data.
3. Reject path traversal and absolute paths before reading files.
4. Never invoke a shell with user-controlled content.
5. Use least privilege for CI and release.
6. Publish verifiable artifacts with checksums and an SBOM.
7. Keep the dependency surface small.
8. Do not log document content, asset content, or secrets by default.

## Threat model

| Threat | Impact | Control |
|---|---|---|
| Malformed JSON | Crash or unexpected behavior | Schema validation and typed errors. |
| Unknown fields | Silent contract drift | Closed objects and negative tests. |
| Path traversal | Read files outside the asset root | Path normalization and real-path checks. |
| Absolute path in document | Read arbitrary files | Reject absolute and UNC paths. |
| Symlink escape | Read outside the root | Resolve symlinks and check the target. |
| Raw Typst abuse | Read workspace files or run expensive layout | Treat raw as trusted; external sandbox for untrusted input. |
| Compiler command injection | Arbitrary command execution | Argument arrays, no shell. |
| Compiler timeout | Resource exhaustion | Configurable timeout and process termination. |
| Huge raw or asset input | Memory or disk exhaustion | Size limits and streaming where practical. |
| Malicious Typst binary | Arbitrary code execution | User-installed compiler; version check; trust boundary documented. |
| Dependency compromise | Supply-chain compromise | Lockfiles, review, scanning, checksums. |
| Release credential leak | Unauthorized publish | OIDC, protected environment, least privilege. |
| Artifact tampering | Users install altered packages | Checksums and registry integrity; signing deferred. |
| Log leakage | Sensitive document content exposed | No content logging by default. |
| Temp file leakage | Document content left on disk | Clean workspace after compilation. |

## Trust boundaries

```mermaid
flowchart LR
  U["Untrusted document data"] --> V["Validation"]
  V --> M["Trusted model"]
  M --> E["Emitter"]
  E --> W["Temporary workspace"]
  A["Asset root"] --> W
  W --> C["Typst CLI"]
  C --> P["PDF"]
  R["Raw Typst"] --> E
```

Raw Typst crosses the boundary from data to code. Typcast does not sandbox it.
Applications that accept raw Typst from untrusted users must run the compiler in
an operating-system sandbox or a separate worker with restricted filesystem and
network access.

## License

- The repository and packages use Apache-2.0.
- `LICENSE` is present at the repository root.
- `NOTICE` is added only when third-party content requires it.
- Dependency licenses must be compatible with Apache-2.0.
- A license inventory is maintained for direct dependencies.
- License changes require an explicit decision and a major version.

## Vulnerability reporting

`SECURITY.md` defines the private reporting channel, the supported versions,
the response targets, the disclosure process, and the request not to open
public issues for vulnerabilities.

The response targets are:

| Stage | Target |
|---|---|
| Acknowledgement of a valid report | 3 business days |
| Initial triage and impact assessment | 7 business days |
| Fix or mitigation plan for critical and high severity issues | 14 calendar days |
| Fix release for critical and high severity issues | 30 calendar days |
| Coordinated disclosure window after a fix ships | 90 days |

Severity is assessed with CVSS 3.1 as a starting point. Reports that are not
vulnerabilities are answered privately and tracked until the reporter agrees
with the classification.

## Secrets

- No secrets in the repository.
- Secret scanning and push protection are enabled.
- `.gitignore` includes `.env` patterns, and the repository checks enforce it.
- CI does not print environment variables.
- Release credentials are environment secrets or OIDC tokens.
- Pull requests from forks do not receive secrets.
- Logs do not include tokens, document content, or asset content.

## Dependencies

- Direct dependencies are reviewed before addition.
- Bazel module changes require review.
- Python and npm lockfiles are committed when the ecosystem provides them.
- Dependabot or Renovate is enabled for supported ecosystems. Dependabot is
  enabled, and `.github/dependabot.yml` covers the module file of Bazel, the
  root npm manifest, the npm manifest of the TypeScript SDK, and the Python
  manifest of the Python SDK. The repository checks reject a dependency
  manifest that no update covers.
- Bazel dependencies are reviewed manually.
- License inventory covers direct dependencies.
- A dependency with an incompatible license is rejected.
- A dependency with a known critical vulnerability blocks release until
  resolved or explicitly accepted.

## Compiler security

- The compiler is user-installed and not bundled.
- The adapter checks the version.
- The adapter runs without a shell.
- The adapter sets `--root` to the temporary workspace.
- The adapter copies only referenced assets.
- The adapter does not fetch packages.
- The adapter applies a timeout.
- The adapter cleans the workspace.
- The adapter does not claim to sandbox raw Typst.
- The compiler runs with the user's permissions.

## Artifact security

- Every release artifact has a SHA-256 checksum.
- An SBOM is attached to the release.
- The release environment is protected and requires approval.
- Release jobs use least privilege.
- Artifacts are built from the tagged commit.
- Install tests run against the built artifacts.
- Artifact signing and SLSA provenance are Post-MVP.
- Registry-native attestations, such as npm provenance, are optional.
- Registry integrity is relied on for transport and storage.

## Release identity

The identity of a release is the ref that triggered the release lane, and the
lane proves that the ref is a tag before any other job runs.

- The lane runs only on a tag, and a manual dispatch must name the same tag as
  the ref that triggered it.
- The manual input names neither the checkout, nor the identity of the
  release, nor the concurrency lock.
- Every checkout of the lane reads the ref that triggered the lane, so that
  every artifact comes from the ref that the preflight proved.
- The scripts of the lane hold no context expression, so no value of the
  context becomes a part of a command line.
- Every job of the lane waits for the preflight, and every publishing job waits
  for every gate.
- The repository gate rejects a release workflow that breaks these rules, so a
  change that weakens them fails the documentation gate of the pull request.

The environment `release` exists with a branch policy, but it names no
required reviewer yet, so the approval of a publication is not enforced. The
secret `NPM_TOKEN` of the environment is not configured yet, so the
publication to npm cannot run. Both are settings of the repository, and the
code of the lane names them without assuming a value.

## Data handling

- The SDK does not send documents over the network.
- The SDK does not collect telemetry.
- The SDK does not log document content by default.
- The SDK does not write files except when the caller requests an output path or
  a temporary workspace is needed for compilation.
- Temporary workspaces are removed after use.
- Error details may include file paths; callers should treat diagnostics as
  sensitive when paths reveal internal structure.

## Current gaps

| Gap | Impact | Status |
|---|---|---|
| No `LICENSE` | Cannot publish legally. | CLOSED. `LICENSE` present. |
| No `SECURITY.md` | No disclosure channel. | CLOSED. `SECURITY.md` present. |
| No secret scanning configuration | Leaks are not detected. | CLOSED. Secret scanning and push protection are enabled in the settings of the repository. |
| No dependency update bot | Vulnerabilities age. | CLOSED. The security updates of Dependabot are enabled, and `.github/dependabot.yml` covers every dependency manifest. |
| No SBOM | Release lacks supply-chain record. | CLOSED. The builder writes a CycloneDX 1.6 JSON bill of materials, and the release lane attaches it. |
| No checksums | Artifacts are not independently verifiable. | CLOSED. The builder writes `SHA256SUMS`, and the release lane attaches it. |
| No release environment | Publishing is not protected. | OPEN. The environment `release` exists with a branch policy, but it names no required reviewer yet, so the approval of a publication is not enforced. |
| No npm token | The publication to npm cannot run. | OPEN. The secret `NPM_TOKEN` of the environment `release` is not configured. The lane names the secret and the maintainers set it. |
| `.gitignore` lacks `.env` | Accidental secret commit risk. | CLOSED. The ignore file holds the `.env` and `.env.*` patterns, and the repository checks enforce it. |
| Raw Typst not sandboxed | Untrusted raw input is dangerous. | CONFIRMED limitation |

## Requirements

| ID | Requirement | Status | Verification |
|---|---|---|---|
| SEC-001 | The repository and packages MUST use Apache-2.0. | CONFIRMED | License check. |
| SEC-002 | `LICENSE` MUST exist before publication. | IMPLEMENTED | `LICENSE` present at the repository root. |
| SEC-003 | `SECURITY.md` MUST define private disclosure. | IMPLEMENTED | `//scripts:repository_checks` rejects a policy that names no private channel and a policy that sends a reporter to a public issue. |
| SEC-004 | Secret scanning and push protection MUST be enabled. | IMPLEMENTED | The settings of the repository report secret scanning and push protection as enabled. |
| SEC-005 | `.gitignore` MUST include `.env` patterns. | IMPLEMENTED | `//scripts:repository_checks` rejects an ignore file without the `.env` and `.env.*` patterns. |
| SEC-006 | Dependencies MUST be reviewed before addition. | CONFIRMED | Process review. |
| SEC-007 | Dependency updates MUST be automated where supported. | IMPLEMENTED | The settings of the repository enable the security updates of Dependabot, and `.github/dependabot.yml` covers every dependency manifest; `//scripts:repository_checks` rejects a manifest that no update covers. |
| SEC-008 | A license inventory MUST exist for direct dependencies. | CONFIRMED | Release check. |
| SEC-009 | A SBOM MUST be attached to each release. | IMPLEMENTED | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`, and the `release` job of the release lane attaches the file. |
| SEC-010 | SHA-256 checksums MUST be published for artifacts. | IMPLEMENTED | `//tools/packaging:build_package checksums`; the checksum case of `//tools/packaging/tests:packaging_tests`, and the `release` job of the release lane attaches the file. |
| SEC-011 | Release workflows MUST use least privilege. | CONFIRMED | Workflow review. |
| SEC-012 | Release credentials MUST NOT be stored in the repository. | CONFIRMED | Workflow review. |
| SEC-013 | The compiler MUST be invoked without a shell. | CONFIRMED | Code review. |
| SEC-014 | The compiler MUST run with `--root` set to the workspace. | CONFIRMED | Command review. |
| SEC-015 | Path traversal MUST be rejected before file reads. | CONFIRMED | Negative test. |
| SEC-016 | Absolute and UNC paths MUST be rejected. | CONFIRMED | Negative test. |
| SEC-017 | Symlinks MUST be checked after resolution. | CONFIRMED | Symlink test. |
| SEC-018 | The SDK MUST NOT collect telemetry. | CONFIRMED | Code review. |
| SEC-019 | The SDK MUST NOT log document content by default. | CONFIRMED | Code review. |
| SEC-020 | Temporary workspaces MUST be cleaned after compilation. | CONFIRMED | Workspace test. |
| SEC-021 | Raw Typst MUST be documented as trusted input. | CONFIRMED | Documentation review. |
| SEC-022 | A dependency with a critical vulnerability MUST block release. | CONFIRMED | Release review. |
| SEC-023 | Artifact signing and SLSA provenance MUST be Post-MVP. | DEFERRED | Scope review. |
| SEC-024 | The vulnerability response targets MUST be the ones defined in `SECURITY.md` and in this document. | CONFIRMED | Policy review. |
| SEC-025 | The SBOM MUST be generated in CycloneDX 1.6 JSON and attached to each release. | IMPLEMENTED | `//tools/packaging:build_package sbom`; the bill of materials cases of `//tools/packaging/tests:packaging_tests`. |
| SEC-026 | The release lane MUST prove before any other job runs that the ref that triggered it is a tag, and a manual dispatch MUST name the same tag. | IMPLEMENTED | The `preflight` job of `.github/workflows/release.yml`; the repository gate rejects a release workflow whose preflight does not. |
| SEC-027 | The identity of the release, the source of every checkout, and the concurrency lock MUST come from the ref that triggered the release lane, and the scripts of the lane MUST NOT hold a context expression. | IMPLEMENTED | `RELEASE_TAG` is the name of the ref, every checkout reads the ref, the scripts read the environment of their step; the repository gate rejects a release workflow that breaks the rules. |
| SEC-028 | Every job of the release lane MUST wait for the preflight, and every publishing job MUST wait for every gate and MUST use the protected environment `release`. | IMPLEMENTED | The `needs` and the `environment` of the jobs of `.github/workflows/release.yml`; the repository gate rejects a release workflow whose graph breaks the rules. |

## Open questions

- Which maintainers approve the protected environment `release`? The
  environment exists with a branch policy, but it names no required reviewer
  yet, so the approval is not enforced.
- Which tool generates the CycloneDX SBOM?
- Is an external sandbox recommended for all compiler runs or only untrusted
  raw input?
- Should the SDK provide a `--no-network` compiler option if Typst supports one?
- Should the private reporting channel also include a monitored email address?

## Related documents

- [Compiler adapter](../specifications/compiler.md)
- [Assets and modules](../specifications/assets.md)
- [CI/CD](ci-cd.md)
- [Release](release.md)
- [ADR-0011](../decisions/ADR-0011-apache-license.md)
- [ADR-0022](../decisions/ADR-0022-release-artifacts-schema-distribution-and-response-policy.md)
