"""Cross-language contract checks for the compiler adapter.

The shared fixture under `tests/fixtures/compiler/` is the single source of
truth of the contract. This runner reads the manifest and checks that the
Python SDK:

- compiles a document with the fake compiler and reports the version,
- reports the diagnostic that the manifest holds for a case that must fail,
- reports the warning that the manifest holds for a case that warns,
- invokes the compiler with the documented command,
- copies the assets into the workspace and removes the workspace.

The TypeScript runner `tests/contract/compiler.test.mts` reads the same
manifest and the same fake compiler, so a drift in either SDK fails one of the
two contract targets.

Usage:

    bazel test //tests/contract:compiler_py
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from typcast import (
    CompileConfig,
    Document,
    Image,
    Length,
    Margin,
    Metadata,
    Page,
    Paragraph,
    Text,
    compile_pdf,
)
from typcast.diagnostics import Diagnostic, TypcastError

# The name of the fake compiler on the host.
FAKE_NAMES = ("fake_typst.exe", "fake_typst") if os.name == "nt" else ("fake_typst",)

# The environment variables that the fake compiler reads.
FAKE_VARIABLES = (
    "TYPCAST_FAKE_VERSION",
    "TYPCAST_FAKE_VERSION_OUTPUT",
    "TYPCAST_FAKE_EXIT_CODE",
    "TYPCAST_FAKE_STDOUT",
    "TYPCAST_FAKE_STDERR",
    "TYPCAST_FAKE_OUTPUT",
    "TYPCAST_FAKE_SLEEP",
)


def find_fake_compiler() -> Path:
    """Locates the fake compiler in a runfiles tree or in a checkout."""
    candidates: list[Path] = []
    runfiles = os.environ.get("RUNFILES_DIR") or os.environ.get("TEST_SRCDIR")
    workspace = os.environ.get("TEST_WORKSPACE", "_main")
    if runfiles:
        candidates.append(Path(runfiles) / workspace / "tests" / "compiler")
        candidates.append(Path(runfiles) / "tests" / "compiler")
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidates.append(parent / "tests" / "compiler")
    candidates.append(Path.cwd() / "tests" / "compiler")
    candidates.append(Path.cwd() / "bazel-bin" / "tests" / "compiler")
    for directory in candidates:
        for name in FAKE_NAMES:
            candidate = directory / name
            if candidate.is_file():
                return candidate
    raise FileNotFoundError(
        "the fake compiler is not found; run the target through Bazel"
    )


def find_manifest() -> Path:
    """Locates the manifest of the compiler contract."""
    candidates: list[Path] = []
    runfiles = os.environ.get("RUNFILES_DIR") or os.environ.get("TEST_SRCDIR")
    workspace = os.environ.get("TEST_WORKSPACE", "_main")
    if runfiles:
        candidates.append(Path(runfiles) / workspace / "tests" / "fixtures" / "compiler")
        candidates.append(Path(runfiles) / "tests" / "fixtures" / "compiler")
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidates.append(parent / "tests" / "fixtures" / "compiler")
    candidates.append(Path.cwd() / "tests" / "fixtures" / "compiler")
    candidates.append(Path.cwd() / "bazel-bin" / "tests" / "fixtures" / "compiler")
    for candidate in candidates:
        if (candidate / "manifest.json").is_file():
            return candidate / "manifest.json"
    raise FileNotFoundError(
        "the compiler manifest is not found; run the target through Bazel"
    )


def build_document(image: str | None) -> Document:
    """Returns the document that a case of the manifest names."""
    contents: list[Any] = []
    if image is not None:
        contents.append(Image(path=image, alt="A figure"))
    contents.append(Paragraph((Text("Body"),)))
    margin = Margin(
        top=Length(2, "cm"),
        right=Length(2, "cm"),
        bottom=Length(2, "cm"),
        left=Length(2, "cm"),
    )
    return Document(
        metadata=Metadata(title="Title"),
        page=Page(paper="a4", orientation="portrait", margin=margin),
        contents=contents,
        modules=(),
    )


class CompilerContractTests(unittest.TestCase):
    """Checks the compiler adapter against the shared manifest."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fake = find_fake_compiler()
        cls.manifest = json.loads(find_manifest().read_text(encoding="utf-8"))

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.record = self.root / "record.json"
        self.environment = dict(os.environ)
        os.environ["TYPCAST_FAKE_RECORD"] = str(self.record)

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self.environment)
        self.temporary.cleanup()

    def scenario(self, values: dict[str, str]) -> None:
        """Sets the scenario of the fake compiler."""
        for name in FAKE_VARIABLES:
            os.environ.pop(name, None)
        for name, value in values.items():
            os.environ[name] = value

    def recorded(self) -> dict[str, Any]:
        """Returns the record of the last invocation of the fake."""
        return json.loads(self.record.read_text(encoding="utf-8"))

    def compilation(self) -> dict[str, Any] | None:
        """Returns the record of the compilation, or None when there was none.

        A case that fails before the compilation, such as a case with a
        missing compiler, holds no record of a compilation.
        """
        if not self.record.is_file():
            return None
        record = json.loads(self.record.read_text(encoding="utf-8"))
        if not record["argv"] or record["argv"][0] != "compile":
            return None
        return record

    def configuration(self, case: dict[str, Any]) -> CompileConfig:
        """Returns the configuration of a case of the manifest."""
        compiler = case.get("compiler", "fake")
        if compiler == "missing":
            typst_path: Path | None = self.root / "missing"
        elif compiler == "directory":
            typst_path = self.root
        else:
            typst_path = self.fake
        asset_root: Path | None = None
        if case.get("asset_root", False):
            asset_root = self.root / "assets"
            (asset_root / "figures").mkdir(parents=True, exist_ok=True)
            (asset_root / "figures" / "revenue.png").write_bytes(b"figure")
        timeout = case.get("timeout_ms")
        return CompileConfig(
            typst_path=typst_path,
            asset_root=asset_root,
            timeout_seconds=(timeout / 1000) if timeout is not None else 60.0,
            allow_unsupported_typst=bool(case.get("allow_unsupported", False)),
        )

    def check_diagnostic(
        self,
        case: str,
        diagnostic: Diagnostic,
        expected: dict[str, Any],
    ) -> None:
        """Compares a diagnostic with the expectation of the manifest."""
        self.assertEqual(diagnostic.code, expected["code"], f"{case}: the code")
        self.assertEqual(diagnostic.path, expected["path"], f"{case}: the path")
        self.assertEqual(
            diagnostic.severity, expected["severity"], f"{case}: the severity"
        )
        if "message" in expected:
            self.assertEqual(diagnostic.message, expected["message"], f"{case}: the message")
        if "location" in expected:
            location = diagnostic.location or {}
            for name, value in expected["location"].items():
                self.assertEqual(location.get(name), value, f"{case}: the {name}")

    def check_command(self, case: str) -> None:
        """Compares the command of the invocation with the manifest."""
        record = self.compilation()
        if record is None:
            return
        command = self.manifest["command"]
        argv = record["argv"]
        self.assertEqual(argv[0], "compile", f"{case}: the command")
        for flag, value in command["flags"]:
            self.assertIn(flag, argv, f"{case}: the flag {flag}")
            self.assertEqual(
                argv[argv.index(flag) + 1], value, f"{case}: the value of {flag}"
            )
        root_flag = command["root_flag"]
        self.assertIn(root_flag, argv, f"{case}: the root flag")
        root = argv[argv.index(root_flag) + 1]
        self.assertEqual(record["cwd"], root, f"{case}: the working directory")
        cache_flag = command["cache_flag"]
        self.assertIn(cache_flag, argv, f"{case}: the cache flag")
        self.assertEqual(
            argv[-2], str(Path(root) / command["document_name"]), f"{case}: the input"
        )
        self.assertEqual(
            argv[-1], str(Path(root) / command["output_name"]), f"{case}: the output"
        )

    def check_workspace(self, case: str, entry: dict[str, Any]) -> None:
        """Compares the files of the workspace with the manifest."""
        record = self.compilation()
        if record is None:
            return
        files = record["files"]
        for name in self.manifest["workspace"]["files"]:
            self.assertIn(name, files, f"{case}: the workspace holds {name}")
        for name in entry.get("workspace_files", []):
            self.assertIn(name, files, f"{case}: the workspace holds {name}")

    def check_removed(self, case: str) -> None:
        """Checks that the workspace of the compilation is gone."""
        record = self.compilation()
        if record is None:
            return
        self.assertFalse(
            Path(record["cwd"]).exists(),
            f"{case}: the workspace must be removed",
        )

    def run_case(self, entry: dict[str, Any]) -> None:
        """Runs one case of the manifest."""
        name = entry["name"]
        self.scenario(entry.get("environment", {}))
        document = build_document(entry.get("image"))
        config = self.configuration(entry)
        expected = entry.get("error")
        if expected is not None:
            with self.assertRaises(TypcastError) as caught:
                compile_pdf(document, config=config)
            self.check_diagnostic(name, caught.exception.diagnostics[0], expected)
            self.check_command(name)
            self.check_removed(name)
            return
        result = compile_pdf(document, config=config)
        if "version" in entry:
            self.assertEqual(result.compiler_version, entry["version"], f"{name}: the version")
        warning = entry.get("warning")
        if warning is not None:
            self.assertEqual(len(result.diagnostics), 1, f"{name}: the warning count")
            self.check_diagnostic(name, result.diagnostics[0], warning)
        else:
            self.assertEqual(result.diagnostics, (), f"{name}: the warning count")
        self.check_command(name)
        self.check_workspace(name, entry)
        self.check_removed(name)

    def test_the_manifest_holds_the_cases(self) -> None:
        cases = self.manifest["cases"]
        self.assertGreater(len(cases), 0)
        names = [entry["name"] for entry in cases]
        self.assertEqual(len(names), len(set(names)))

    def test_every_case_of_the_manifest(self) -> None:
        for entry in self.manifest["cases"]:
            with self.subTest(case=entry["name"]):
                self.run_case(entry)


if __name__ == "__main__":
    unittest.main()
