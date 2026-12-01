"""Unit tests of the repository structure checks.

The tests build a synthetic repository for every case, so that every rule of
the checks is exercised without touching the checkout of the repository.
"""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_repository import (
    Report,
    check_bazel_packages,
    check_bazel_version,
    check_decision_template,
    check_dependabot,
    check_gate_independence,
    check_generated_artifacts,
    check_gitignore,
    check_npm_package_name,
    check_package_licenses,
    check_package_metadata,
    check_python_import_path,
    check_python_packages,
    check_scope_document,
    check_security_policy,
    check_sdk_isolation,
    check_sdk_version,
    check_specs_dependencies,
    check_test_modules,
    check_toolchain,
    check_typescript_version,
)

MODULE_BAZEL = """module(
    name = "typcast",
    version = "0.1.0",
)

bazel_dep(
    name = "rules_python",
    version = "2.5.1",
)

python = use_extension(
    "@rules_python//python/extensions:python.bzl",
    "python",
)

python.defaults(
    python_version = "3.14",
)

python.toolchain(
    python_version = "3.14",
)

typescript = use_extension(
    "@aspect_rules_ts//ts:extensions.bzl",
    "typescript",
    dev_dependency = True,
)

typescript.deps(
    version_from = "//:package.json",
)
"""

WORKSPACE_MANIFEST = {
    "name": "typcast-workspace",
    "private": True,
    "version": "0.1.0",
    "devDependencies": {"typescript": "5.9.3"},
}

SDK_MANIFEST = {
    "name": "typcast",
    "version": "0.1.0",
    "license": "Apache-2.0",
    "type": "module",
    "sideEffects": False,
    "engines": {"node": ">=22"},
    "main": "./lib/src/index.js",
    "module": "./lib/src/index.js",
    "types": "./lib/src/index.d.ts",
    "exports": {".": {"types": "./lib/src/index.d.ts", "import": "./lib/src/index.js"}},
    "files": ["lib", "README.md", "LICENSE"],
    "repository": {"type": "git", "url": "git+https://github.com/zuudevs/typcast.git"},
    "homepage": "https://github.com/zuudevs/typcast#readme",
    "bugs": {"url": "https://github.com/zuudevs/typcast/issues"},
}

PYPROJECT = """[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "typcast"
version = "0.1.0"
description = "The Python SDK of Typcast."
readme = "README.md"
requires-python = ">=3.11"
license = "Apache-2.0"
license-files = ["LICENSE"]
authors = [{ name = "The maintainers", email = "maintainers@example.com" }]
maintainers = [{ name = "The maintainers", email = "maintainers@example.com" }]
classifiers = ["Typing :: Typed"]
dependencies = []

[project.urls]
Homepage = "https://github.com/zuudevs/typcast"
"""

LICENSE_TEXT = "                                 Apache License\n"

CHANGELOG = "# Changelog\n\n## [Unreleased]\n"

ADR = """# ADR-0001: A decision

Status: Accepted
Date: 2026-11-24
Supersedes: none
Superseded by: none

## Context

The context of the decision.

## Decision

The decision.

## Consequences

The consequences of the decision.

## Alternatives considered

The alternatives that were rejected.

## References

The references of the decision.
"""

SCHEMA_ID = (
    "https://raw.githubusercontent.com/zuudevs/typcast/v0.1.0/specs/schemas/"
)


def write(path: Path, text: str) -> None:
    """Writes a file and creates the directory of the file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, document: object) -> None:
    """Writes a JSON document."""
    write(path, json.dumps(document, indent=2) + "\n")


def write_build(path: Path) -> None:
    """Writes a minimal Bazel package file."""
    write(path, "package(default_visibility = [\"//visibility:public\"])\n")


def make_repository(root: Path) -> Path:
    """Builds a repository that satisfies every rule of the checks."""
    write(root / "MODULE.bazel", MODULE_BAZEL)
    write(root / "MODULE.bazel.lock", "{}\n")
    write(root / "BUILD.bazel", "package(default_visibility = [\"//visibility:public\"])\n")
    write(root / ".bazelversion", "9.3.3\n")
    write_json(root / "package.json", WORKSPACE_MANIFEST)
    write(root / "CHANGELOG.md", CHANGELOG)
    write(root / "LICENSE", LICENSE_TEXT)
    write(root / ".gitignore", "/bazel-*\n\n.env\n.env.*\n")
    write(root / "README.md", "# Typcast\n\n[scope](docs/product/vision-and-scope.md)\n")
    write(
        root / "SECURITY.md",
        "# Security policy\n\n## Reporting a vulnerability\n\n"
        "Report privately through the private advisory form.\n",
    )
    write(
        root / "docs" / "product" / "vision-and-scope.md",
        "# Vision and scope\n\nThe scope of the project.\n",
    )
    write(root / ".github" / "workflows" / "pr.yml", "name: PR\n")
    write(
        root / ".github" / "dependabot.yml",
        "version: 2\n\n"
        "updates:\n"
        "  - package-ecosystem: bazel\n"
        "    directory: \"/\"\n"
        "  - package-ecosystem: npm\n"
        "    directory: \"/\"\n"
        "  - package-ecosystem: npm\n"
        "    directory: \"/packages/typescript\"\n"
        "  - package-ecosystem: pip\n"
        "    directory: \"/packages/python\"\n",
    )

    write(root / "packages" / "python" / "pyproject.toml", PYPROJECT)
    write(root / "packages" / "python" / "LICENSE", LICENSE_TEXT)
    write(root / "packages" / "python" / "src" / "typcast" / "__init__.py", "")
    write(
        root / "packages" / "python" / "src" / "typcast" / "version.py",
        '__version__ = "0.1.0"\n',
    )
    write_build(root / "packages" / "python" / "BUILD.bazel")
    write_json(root / "packages" / "typescript" / "package.json", SDK_MANIFEST)
    write(
        root / "packages" / "typescript" / "src" / "index.ts",
        "export const version = '0.1.0';\n",
    )
    write(
        root / "packages" / "typescript" / "src" / "version.ts",
        'export const VERSION = "0.1.0";\n',
    )
    write_build(root / "packages" / "typescript" / "BUILD.bazel")
    write(root / "packages" / "typescript" / "LICENSE", LICENSE_TEXT)

    write(root / "scripts" / "__init__.py", "")
    write(root / "scripts" / "validate_docs.py", '"""The gate."""\n')
    write_build(root / "scripts" / "BUILD.bazel")
    write(root / "scripts" / "tests" / "__init__.py", "")
    write(
        root / "scripts" / "tests" / "test_gate.py",
        '"""The tests."""\n\n\nif __name__ == "__main__":\n    pass\n',
    )
    write_build(root / "scripts" / "tests" / "BUILD.bazel")

    write(root / "tools" / "publish" / "src" / "typcast_publish" / "__init__.py", "")
    write(
        root / "tools" / "publish" / "src" / "typcast_publish" / "publisher.py",
        '"""The publisher."""\n',
    )
    write_build(root / "tools" / "publish" / "BUILD.bazel")

    write(root / "specs" / "schemas" / "schema_tests.py", '"""The tests."""\n')
    write_build(root / "specs" / "schemas" / "BUILD.bazel")
    write_json(
        root / "specs" / "schemas" / "validator.schema.json",
        {"$id": SCHEMA_ID + "validator.schema.json"},
    )
    write_json(
        root / "specs" / "schemas" / "definitions" / "bound.schema.json",
        {"$id": SCHEMA_ID + "definitions/bound.schema.json"},
    )
    write_json(
        root / "specs" / "schemas" / "definitions" / "node.schema.json",
        {"$id": SCHEMA_ID + "definitions/node.schema.json"},
    )
    write_build(root / "specs" / "schemas" / "definitions" / "BUILD.bazel")
    for name in ("alignment", "length", "paper"):
        write(
            root
            / "specs"
            / "schemas"
            / "templates"
            / "api"
            / "types"
            / f"{name}.schema.json.tmpl",
            json.dumps({"$id": SCHEMA_ID + f"api/types/{name}.schema.json"}) + "\n",
        )
    write_build(
        root / "specs" / "schemas" / "templates" / "api" / "types" / "BUILD.bazel"
    )

    write(root / "docs" / "decisions" / "ADR-0001-a-decision.md", ADR)
    return root


class RepositoryCheckTests(unittest.TestCase):
    """Exercises every rule of the repository checks."""

    def setUp(self) -> None:
        self.temporary_directory = TemporaryDirectory()
        self.root = make_repository(Path(self.temporary_directory.name))

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def run_check(self, check) -> Report:
        """Runs a check and returns its report."""
        report = Report()
        check(self.root, report)
        return report

    def test_a_valid_repository_has_no_problem(self) -> None:
        report = Report()
        check_specs_dependencies(self.root, report)
        check_sdk_isolation(self.root, report)
        check_gate_independence(self.root, report)
        check_python_packages(self.root, report)
        check_test_modules(self.root, report)
        check_toolchain(self.root, report)
        check_typescript_version(self.root, report)
        check_sdk_version(self.root, report)
        check_python_import_path(self.root, report)
        check_decision_template(self.root, report)
        check_generated_artifacts(self.root, report)
        check_bazel_packages(self.root, report)
        check_bazel_version(self.root, report)
        check_gitignore(self.root, report)
        check_npm_package_name(self.root, report)
        check_package_metadata(self.root, report)
        check_package_licenses(self.root, report)
        check_dependabot(self.root, report)
        check_security_policy(self.root, report)
        check_scope_document(self.root, report)

        self.assertEqual(report.errors, [])

    def test_a_specs_module_that_imports_the_sdk_is_reported(self) -> None:
        write(
            self.root / "specs" / "schemas" / "schema_tests.py",
            "import typcast\n",
        )

        report = self.run_check(check_specs_dependencies)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("must not depend on SDK code", report.errors[0])

    def test_a_specs_module_that_imports_a_tool_is_accepted(self) -> None:
        write(
            self.root / "specs" / "schemas" / "schema_tests.py",
            "import typcast_publish\n",
        )

        report = self.run_check(check_specs_dependencies)

        self.assertEqual(report.errors, [])

    def test_a_specs_typescript_file_that_imports_the_sdk_is_reported(self) -> None:
        write(
            self.root / "specs" / "schemas" / "helper.ts",
            'import { model } from "typcast";\n',
        )

        report = self.run_check(check_specs_dependencies)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("must not depend on SDK code", report.errors[0])

    def test_an_sdk_that_imports_the_other_sdk_is_reported(self) -> None:
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "__init__.py",
            "from typcast_publish.publisher import publish\n",
        )

        report = self.run_check(check_sdk_isolation)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("must not depend on each other", report.errors[0])

    def test_an_sdk_that_imports_the_standard_library_is_accepted(self) -> None:
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "__init__.py",
            "import json\nimport pathlib\n",
        )

        report = self.run_check(check_sdk_isolation)

        self.assertEqual(report.errors, [])

    def test_a_typescript_import_that_leaves_the_sdk_is_reported(self) -> None:
        write(
            self.root / "packages" / "typescript" / "src" / "index.ts",
            'export { helper } from "../../python/src/typcast";\n',
        )

        report = self.run_check(check_sdk_isolation)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("must not depend on each other", report.errors[0])

    def test_a_typescript_import_inside_the_sdk_is_accepted(self) -> None:
        write(
            self.root / "packages" / "typescript" / "src" / "helper.ts",
            "export const helper = 1;\n",
        )
        write(
            self.root / "packages" / "typescript" / "src" / "index.ts",
            'export { helper } from "./helper";\n',
        )

        report = self.run_check(check_sdk_isolation)

        self.assertEqual(report.errors, [])

    def test_a_bazel_output_tree_does_not_own_a_module(self) -> None:
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "models" / "__init__.py",
            "",
        )
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "__init__.py",
            "from typcast.models import Document\n",
        )
        write(
            self.root
            / "bazel-bin"
            / "packages"
            / "python"
            / "tests"
            / "model_tests.exe.runfiles"
            / "_main"
            / "packages"
            / "python"
            / "src"
            / "typcast"
            / "models"
            / "__init__.py",
            "",
        )

        report = self.run_check(check_sdk_isolation)

        self.assertEqual(report.errors, [])

    def test_a_gate_module_that_imports_the_sdk_is_reported(self) -> None:
        write(
            self.root / "scripts" / "validate_docs.py",
            "import typcast\n",
        )

        report = self.run_check(check_gate_independence)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("must not need an SDK installation", report.errors[0])

    def test_a_package_directory_without_an_init_file_is_reported(self) -> None:
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "model" / "node.py",
            '"""The node."""\n',
        )

        report = self.run_check(check_python_packages)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("__init__.py", report.errors[0])

    def test_a_package_directory_with_an_init_file_is_accepted(self) -> None:
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "model" / "node.py",
            '"""The node."""\n',
        )
        write(
            self.root
            / "packages"
            / "python"
            / "src"
            / "typcast"
            / "model"
            / "__init__.py",
            '"""The model."""\n',
        )

        report = self.run_check(check_python_packages)

        self.assertEqual(report.errors, [])

    def test_a_test_module_without_a_main_guard_is_reported(self) -> None:
        write(
            self.root / "scripts" / "tests" / "test_gate.py",
            '"""The tests."""\n',
        )

        report = self.run_check(check_test_modules)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("complete program", report.errors[0])

    def test_a_test_module_with_a_main_guard_is_accepted(self) -> None:
        report = self.run_check(check_test_modules)

        self.assertEqual(report.errors, [])

    def test_a_missing_lock_file_is_reported(self) -> None:
        (self.root / "MODULE.bazel.lock").unlink()

        report = self.run_check(check_toolchain)

        self.assertTrue(
            any("MODULE.bazel.lock is missing" in error for error in report.errors)
        )

    def test_an_empty_lock_file_is_reported(self) -> None:
        write(self.root / "MODULE.bazel.lock", "")

        report = self.run_check(check_toolchain)

        self.assertTrue(
            any("MODULE.bazel.lock is empty" in error for error in report.errors)
        )

    def test_a_missing_python_toolchain_is_reported(self) -> None:
        write(
            self.root / "MODULE.bazel",
            MODULE_BAZEL.replace(
                'python.toolchain(\n    python_version = "3.14",\n)\n', ""
            ),
        )

        report = self.run_check(check_toolchain)

        self.assertTrue(
            any("python.toolchain() is missing" in error for error in report.errors)
        )

    def test_a_system_python_toolchain_is_reported(self) -> None:
        write(
            self.root / "MODULE.bazel",
            MODULE_BAZEL.replace(
                'python.toolchain(\n    python_version = "3.14",\n)',
                'python.toolchain(\n    python_version = "3.14",\n'
                "    system_python = True,\n)",
            ),
        )

        report = self.run_check(check_toolchain)

        self.assertTrue(
            any("must be hermetic" in error for error in report.errors)
        )

    def test_a_different_default_and_toolchain_version_is_reported(self) -> None:
        write(
            self.root / "MODULE.bazel",
            MODULE_BAZEL.replace(
                'python.defaults(\n    python_version = "3.14",\n)',
                'python.defaults(\n    python_version = "3.11",\n)',
            ),
        )

        report = self.run_check(check_toolchain)

        self.assertTrue(
            any("different versions" in error for error in report.errors)
        )

    def test_a_missing_typescript_version_in_the_root_manifest_is_reported(self) -> None:
        write_json(self.root / "package.json", {"name": "typcast-workspace"})

        report = self.run_check(check_typescript_version)

        self.assertTrue(
            any("root manifest must declare" in error for error in report.errors)
        )

    def test_a_range_of_the_typescript_version_is_reported(self) -> None:
        document = dict(WORKSPACE_MANIFEST)
        document["devDependencies"] = {"typescript": "^5.9.3"}
        write_json(self.root / "package.json", document)

        report = self.run_check(check_typescript_version)

        self.assertTrue(
            any("must be exact" in error for error in report.errors)
        )

    def test_a_typescript_dependency_in_the_sdk_manifest_is_reported(self) -> None:
        document = dict(SDK_MANIFEST)
        document["devDependencies"] = {"typescript": "5.9.3"}
        write_json(self.root / "packages" / "typescript" / "package.json", document)

        report = self.run_check(check_typescript_version)

        self.assertTrue(
            any("version comes from the root manifest" in error for error in report.errors)
        )

    def test_a_module_that_does_not_read_the_root_manifest_is_reported(self) -> None:
        write(
            self.root / "MODULE.bazel",
            MODULE_BAZEL.replace(
                'typescript.deps(\n    version_from = "//:package.json",\n)',
                'typescript.deps(\n    version = "5.9.3",\n)',
            ),
        )

        report = self.run_check(check_typescript_version)

        self.assertTrue(
            any("must read the compiler version" in error for error in report.errors)
        )

    def test_an_sdk_version_that_matches_the_manifest_is_accepted(self) -> None:
        report = self.run_check(check_sdk_version)

        self.assertEqual(report.errors, [])

    def test_a_python_sdk_version_that_differs_is_reported(self) -> None:
        write(
            self.root / "packages" / "python" / "src" / "typcast" / "version.py",
            '__version__ = "0.2.0"\n',
        )

        report = self.run_check(check_sdk_version)

        self.assertTrue(
            any("the Python SDK exports version 0.2.0" in error for error in report.errors)
        )

    def test_a_typescript_sdk_version_that_differs_is_reported(self) -> None:
        write(
            self.root / "packages" / "typescript" / "src" / "version.ts",
            'export const VERSION = "0.2.0";\n',
        )

        report = self.run_check(check_sdk_version)

        self.assertTrue(
            any(
                "the TypeScript SDK exports version 0.2.0" in error
                for error in report.errors
            )
        )

    def test_an_sdk_without_a_version_export_is_reported(self) -> None:
        write(
            self.root / "packages" / "typescript" / "src" / "version.ts",
            "export const SCHEMA_VERSION = '1.0.0';\n",
        )

        report = self.run_check(check_sdk_version)

        self.assertTrue(
            any("does not export its version" in error for error in report.errors)
        )

    def test_a_wrong_python_project_name_is_reported(self) -> None:
        write(
            self.root / "packages" / "python" / "pyproject.toml",
            PYPROJECT.replace('name = "typcast"', 'name = "typecast"'),
        )

        report = self.run_check(check_python_import_path)

        self.assertTrue(
            any("the project name must be" in error for error in report.errors)
        )

    def test_a_missing_python_package_is_reported(self) -> None:
        (self.root / "packages" / "python" / "src" / "typcast" / "__init__.py").unlink()

        report = self.run_check(check_python_import_path)

        self.assertTrue(
            any("the import path must be" in error for error in report.errors)
        )

    def test_an_adr_without_a_section_is_reported(self) -> None:
        path = self.root / "docs" / "decisions" / "ADR-0001-a-decision.md"
        write(path, ADR.replace("## Alternatives considered", "## Other options"))

        report = self.run_check(check_decision_template)

        self.assertTrue(
            any("missing the '## Alternatives considered' section" in error
                for error in report.errors)
        )

    def test_an_adr_with_a_wrong_title_is_reported(self) -> None:
        path = self.root / "docs" / "decisions" / "ADR-0001-a-decision.md"
        write(path, ADR.replace("# ADR-0001: A decision", "ADR-0001 A decision"))

        report = self.run_check(check_decision_template)

        self.assertTrue(
            any("the title must be" in error for error in report.errors)
        )

    def test_an_adr_with_a_wrong_date_is_reported(self) -> None:
        path = self.root / "docs" / "decisions" / "ADR-0001-a-decision.md"
        write(path, ADR.replace("Date: 2026-11-24", "Date: 24.11.2026"))

        report = self.run_check(check_decision_template)

        self.assertTrue(
            any("the date must be YYYY-MM-DD" in error for error in report.errors)
        )

    def test_an_adr_with_the_fields_out_of_order_is_reported(self) -> None:
        path = self.root / "docs" / "decisions" / "ADR-0001-a-decision.md"
        write(
            path,
            ADR.replace(
                "Status: Accepted\nDate: 2026-11-24",
                "Date: 2026-11-24\nStatus: Accepted",
            ),
        )

        report = self.run_check(check_decision_template)

        self.assertTrue(
            any("must appear in the order of the template" in error
                for error in report.errors)
        )

    def test_generated_schemas_outside_a_release_commit_are_reported(self) -> None:
        write(
            self.root / "specs" / "schemas" / "api" / "types" / "alignment.schema.json",
            '{"$id": "' + SCHEMA_ID + 'api/types/alignment.schema.json"}\n',
        )

        report = self.run_check(check_generated_artifacts)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("this is not a release commit", report.errors[0])

    def test_generated_schemas_in_a_release_commit_are_accepted(self) -> None:
        write(self.root / "CHANGELOG.md", "# Changelog\n\n## [0.1.0]\n\n- The release.\n")
        write(
            self.root / "specs" / "schemas" / "api" / "types" / "alignment.schema.json",
            '{"$id": "' + SCHEMA_ID + 'api/types/alignment.schema.json"}\n',
        )

        report = self.run_check(check_generated_artifacts)

        self.assertEqual(report.errors, [])

    def test_a_source_file_in_the_root_package_is_reported(self) -> None:
        write(self.root / "loose.py", '"""A loose file."""\n')

        report = self.run_check(check_bazel_packages)

        self.assertEqual(len(report.errors), 1)
        self.assertIn("is in the root package", report.errors[0])

    def test_a_missing_module_file_is_reported(self) -> None:
        (self.root / "MODULE.bazel").unlink()

        report = self.run_check(check_bazel_packages)

        self.assertTrue(
            any("MODULE.bazel is missing" in error for error in report.errors)
        )

    def test_a_missing_bazel_version_is_reported(self) -> None:
        (self.root / ".bazelversion").unlink()

        report = self.run_check(check_bazel_version)

        self.assertTrue(
            any(".bazelversion is missing" in error for error in report.errors)
        )

    def test_a_wrong_bazel_version_is_reported(self) -> None:
        write(self.root / ".bazelversion", "latest\n")

        report = self.run_check(check_bazel_version)

        self.assertTrue(
            any("is not a Bazel version" in error for error in report.errors)
        )

    def test_a_workflow_that_overrides_the_bazel_version_is_reported(self) -> None:
        write(
            self.root / ".github" / "workflows" / "pr.yml",
            "name: PR\nenv:\n  USE_BAZEL_VERSION: 9.0.0\n",
        )

        report = self.run_check(check_bazel_version)

        self.assertTrue(
            any("sets USE_BAZEL_VERSION" in error for error in report.errors)
        )

    def test_an_ignore_file_without_the_environment_patterns_is_reported(self) -> None:
        write(self.root / ".gitignore", "/bazel-*\n")

        report = self.run_check(check_gitignore)

        self.assertTrue(
            any("missing the patterns" in error for error in report.errors)
        )

    def test_a_wrong_npm_package_name_is_reported(self) -> None:
        document = dict(SDK_MANIFEST)
        document["name"] = "@zuudevs/typcast"
        write_json(self.root / "packages" / "typescript" / "package.json", document)

        report = self.run_check(check_npm_package_name)

        self.assertTrue(
            any("the package name must be" in error for error in report.errors)
        )

    def test_a_private_npm_package_is_reported(self) -> None:
        document = dict(SDK_MANIFEST)
        document["private"] = True
        write_json(self.root / "packages" / "typescript" / "package.json", document)

        report = self.run_check(check_package_metadata)

        self.assertTrue(
            any("must not be private" in error for error in report.errors)
        )

    def test_an_npm_package_without_a_license_is_reported(self) -> None:
        document = dict(SDK_MANIFEST)
        document["license"] = "MIT"
        write_json(self.root / "packages" / "typescript" / "package.json", document)

        report = self.run_check(check_package_metadata)

        self.assertTrue(
            any("the license must be 'Apache-2.0'" in error for error in report.errors)
        )

    def test_an_npm_package_without_the_exports_map_is_reported(self) -> None:
        document = dict(SDK_MANIFEST)
        del document["exports"]
        write_json(self.root / "packages" / "typescript" / "package.json", document)

        report = self.run_check(check_package_metadata)

        self.assertTrue(
            any("must declare 'exports'" in error for error in report.errors)
        )

    def test_a_python_package_without_a_readme_is_reported(self) -> None:
        write(
            self.root / "packages" / "python" / "pyproject.toml",
            PYPROJECT.replace('readme = "README.md"\n', ""),
        )

        report = self.run_check(check_package_metadata)

        self.assertTrue(
            any("must declare 'readme'" in error for error in report.errors)
        )

    def test_a_python_package_without_a_license_file_is_reported(self) -> None:
        write(
            self.root / "packages" / "python" / "pyproject.toml",
            PYPROJECT.replace('license-files = ["LICENSE"]\n', ""),
        )

        report = self.run_check(check_package_metadata)

        self.assertTrue(
            any("must declare 'license-files'" in error for error in report.errors)
        )

    def test_a_package_license_that_differs_is_reported(self) -> None:
        write(self.root / "packages" / "python" / "LICENSE", "another license\n")

        report = self.run_check(check_package_licenses)

        self.assertTrue(
            any("the license differs" in error for error in report.errors)
        )

    def test_the_licenses_of_the_packages_are_accepted(self) -> None:
        report = Report()
        checked = check_package_licenses(self.root, report)

        self.assertEqual(report.errors, [])
        self.assertEqual(checked, 2)

    def test_a_security_policy_without_a_private_channel_is_reported(self) -> None:
        write(
            self.root / "SECURITY.md",
            "# Security policy\n\n## Reporting a vulnerability\n\n"
            "Open a new issue on the tracker.\n",
        )

        report = self.run_check(check_security_policy)

        self.assertEqual(len(report.errors), 2)

    def test_a_missing_dependency_configuration_is_reported(self) -> None:
        (self.root / ".github" / "dependabot.yml").unlink()

        report = self.run_check(check_dependabot)

        self.assertTrue(
            any(".github/dependabot.yml: is missing" in error for error in report.errors)
        )

    def test_an_uncovered_dependency_manifest_is_reported(self) -> None:
        write(
            self.root / ".github" / "dependabot.yml",
            "version: 2\n\n"
            "updates:\n"
            "  - package-ecosystem: bazel\n"
            "    directory: \"/\"\n",
        )

        report = self.run_check(check_dependabot)

        self.assertTrue(
            any("no update for:" in error for error in report.errors)
        )

    def test_a_missing_scope_document_is_reported(self) -> None:
        (self.root / "docs" / "product" / "vision-and-scope.md").unlink()

        report = self.run_check(check_scope_document)

        self.assertTrue(
            any("must publish a scope document" in error for error in report.errors)
        )

    def test_a_readme_without_the_scope_link_is_reported(self) -> None:
        write(self.root / "README.md", "# Typcast\n")

        report = self.run_check(check_scope_document)

        self.assertTrue(
            any("must link the scope document" in error for error in report.errors)
        )


if __name__ == "__main__":
    unittest.main()
