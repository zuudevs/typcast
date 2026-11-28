"""Unit tests of the compiler adapter.

The tests use the fake compiler of `tests/compiler/fake_typst.py`, so that
they run without a Typst installation. The fake records the arguments and the
working directory of the invocation, and the scenario of every case comes
from the environment of the test.

Usage:

    bazel test //packages/python/tests:compiler_tests
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any

from typcast import (
    CODE_COMPILER_BAD_VERSION,
    CODE_COMPILER_FAILED,
    CODE_COMPILER_INVALID_OUTPUT,
    CODE_COMPILER_NOT_FOUND,
    CODE_COMPILER_TIMEOUT,
    CODE_COMPILER_UNSUPPORTED,
    CODE_INVALID_ASSET_ROOT,
    CODE_INVALID_COMPILER_PATH,
    CODE_INVALID_TIMEOUT,
    CompileConfig,
    CompileError,
    ConfigError,
    Document,
    Image,
    Length,
    Margin,
    Metadata,
    Module,
    Page,
    Paragraph,
    Text,
    ValidationError,
    compile_pdf,
)
from typcast.diagnostics import CODE_INVALID_ARGUMENT, ApiUsageError

# The name of the fake compiler on the host.
FAKE_NAMES = ("fake_typst.exe", "fake_typst") if os.name == "nt" else ("fake_typst",)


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


def build_document(
    contents: list[Any] | None = None,
    modules: tuple[Module, ...] = (),
) -> Document:
    """Returns a document that the tests compile."""
    margin = Margin(
        top=Length(2, "cm"),
        right=Length(2, "cm"),
        bottom=Length(2, "cm"),
        left=Length(2, "cm"),
    )
    blocks = contents if contents is not None else [Paragraph((Text("Body"),))]
    return Document(
        metadata=Metadata(title="Title"),
        page=Page(paper="a4", orientation="portrait", margin=margin),
        contents=blocks,
        modules=modules,
    )


class CompilerTests(unittest.TestCase):
    """Checks the compiler adapter against the fake compiler."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.fake = find_fake_compiler()

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.record = Path(self.temporary.name) / "record.json"
        self.environment = dict(os.environ)
        os.environ["TYPCAST_FAKE_RECORD"] = str(self.record)

    def tearDown(self) -> None:
        os.environ.clear()
        os.environ.update(self.environment)
        self.temporary.cleanup()

    def scenario(self, **values: str) -> None:
        """Sets the scenario of the fake compiler."""
        for name in (
            "TYPCAST_FAKE_VERSION",
            "TYPCAST_FAKE_VERSION_OUTPUT",
            "TYPCAST_FAKE_EXIT_CODE",
            "TYPCAST_FAKE_STDOUT",
            "TYPCAST_FAKE_STDERR",
            "TYPCAST_FAKE_OUTPUT",
            "TYPCAST_FAKE_SLEEP",
        ):
            os.environ.pop(name, None)
        for name, value in values.items():
            os.environ[name] = value

    def recorded(self) -> dict[str, Any]:
        """Returns the record of the last invocation of the fake."""
        return json.loads(self.record.read_text(encoding="utf-8"))

    def test_the_adapter_returns_the_pdf_of_the_document(self) -> None:
        result = compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        self.assertIsNotNone(result.pdf)
        assert result.pdf is not None
        self.assertTrue(result.pdf.startswith(b"%PDF-"))
        self.assertIsNone(result.path)
        self.assertEqual(result.compiler_version, "0.15.1")
        self.assertEqual(result.diagnostics, ())
        self.assertGreaterEqual(result.duration_ms, 0)

    def test_the_adapter_writes_the_pdf_to_a_path(self) -> None:
        target = Path(self.temporary.name) / "out" / "report.pdf"
        result = compile_pdf(
            build_document(),
            target,
            CompileConfig(typst_path=self.fake),
        )
        self.assertIsNone(result.pdf)
        self.assertEqual(result.path, target)
        self.assertTrue(target.is_file())
        self.assertTrue(target.read_bytes().startswith(b"%PDF-"))

    def test_the_adapter_leaves_no_partial_output_on_failure(self) -> None:
        self.scenario(TYPCAST_FAKE_EXIT_CODE="1")
        target = Path(self.temporary.name) / "report.pdf"
        with self.assertRaises(CompileError):
            compile_pdf(build_document(), target, CompileConfig(typst_path=self.fake))
        self.assertFalse(target.exists())

    def test_the_adapter_uses_the_documented_command(self) -> None:
        compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        record = self.recorded()
        argv = record["argv"]
        self.assertEqual(argv[0], "compile")
        self.assertIn("--root", argv)
        self.assertIn("--format", argv)
        self.assertEqual(argv[argv.index("--format") + 1], "pdf")
        self.assertIn("--diagnostic-format", argv)
        self.assertEqual(argv[argv.index("--diagnostic-format") + 1], "short")
        root = argv[argv.index("--root") + 1]
        self.assertEqual(argv[-2], str(Path(root) / "document.typ"))
        self.assertEqual(argv[-1], str(Path(root) / "output.pdf"))
        self.assertEqual(record["cwd"], root)

    def test_the_adapter_removes_the_workspace(self) -> None:
        compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        record = self.recorded()
        self.assertFalse(Path(record["cwd"]).exists())

    def test_the_adapter_copies_the_assets_into_the_workspace(self) -> None:
        root = Path(self.temporary.name) / "assets"
        (root / "figures").mkdir(parents=True)
        (root / "figures" / "revenue.png").write_bytes(b"figure")
        document = build_document(
            contents=[
                Image(path="figures/revenue.png", alt="A figure"),
                Paragraph((Text("Body"),)),
            ]
        )
        compile_pdf(
            document,
            config=CompileConfig(typst_path=self.fake, asset_root=root),
        )
        files = self.recorded()["files"]
        self.assertIn("document.typ", files)
        self.assertIn("figures/revenue.png", files)
        self.assertIn("packages/", files)
        self.assertIn("package-cache/", files)

    def test_the_adapter_requires_an_asset_root_for_a_document_with_an_image(
        self,
    ) -> None:
        document = build_document(
            contents=[
                Image(path="figures/revenue.png", alt="A figure"),
                Paragraph((Text("Body"),)),
            ]
        )
        with self.assertRaises(ConfigError) as caught:
            compile_pdf(document, config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_ASSET_ROOT)
        self.assertEqual(diagnostic.path, "/asset_root")

    def test_the_adapter_reports_a_missing_compiler(self) -> None:
        missing = Path(self.temporary.name) / "typst"
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=missing))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_NOT_FOUND)

    def test_the_adapter_rejects_a_compiler_path_that_is_a_directory(self) -> None:
        with self.assertRaises(ConfigError) as caught:
            compile_pdf(
                build_document(),
                config=CompileConfig(typst_path=Path(self.temporary.name)),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_COMPILER_PATH)
        self.assertEqual(diagnostic.path, "/typst_path")

    def test_the_adapter_rejects_an_unsupported_version(self) -> None:
        self.scenario(TYPCAST_FAKE_VERSION="0.14.0")
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_UNSUPPORTED)
        self.assertEqual(diagnostic.details["version"], "0.14.0")

    def test_the_adapter_allows_an_unsupported_version_with_a_warning(self) -> None:
        self.scenario(TYPCAST_FAKE_VERSION="0.14.0")
        result = compile_pdf(
            build_document(),
            config=CompileConfig(typst_path=self.fake, allow_unsupported_typst=True),
        )
        self.assertEqual(len(result.diagnostics), 1)
        warning = result.diagnostics[0]
        self.assertEqual(warning.code, CODE_COMPILER_UNSUPPORTED)
        self.assertEqual(warning.severity, "warning")
        self.assertEqual(result.compiler_version, "0.14.0")

    def test_the_adapter_reports_an_unparsable_version(self) -> None:
        self.scenario(TYPCAST_FAKE_VERSION_OUTPUT="typst without a version")
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_BAD_VERSION)

    def test_the_adapter_reports_a_failed_compilation(self) -> None:
        self.scenario(
            TYPCAST_FAKE_EXIT_CODE="1",
            TYPCAST_FAKE_STDERR="document.typ:3:5: error: unknown variable\n",
        )
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_FAILED)
        self.assertEqual(diagnostic.message, "unknown variable")
        assert diagnostic.location is not None
        self.assertEqual(diagnostic.location["file"], "document.typ")
        self.assertEqual(diagnostic.location["line"], 3)
        self.assertEqual(diagnostic.location["column"], 5)
        self.assertEqual(diagnostic.details["exit_code"], 1)
        self.assertIn("raw", diagnostic.details)

    def test_the_adapter_reports_the_raw_output_of_a_failure(self) -> None:
        self.scenario(TYPCAST_FAKE_EXIT_CODE="1", TYPCAST_FAKE_STDERR="boom\n")
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_FAILED)
        self.assertEqual(diagnostic.details["raw"], "boom\n")
        self.assertIsNone(diagnostic.location)

    def test_the_adapter_reports_a_warning_of_the_compiler(self) -> None:
        self.scenario(TYPCAST_FAKE_STDERR="document.typ:1:1: warning: a hint\n")
        result = compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        self.assertEqual(len(result.diagnostics), 1)
        warning = result.diagnostics[0]
        self.assertEqual(warning.code, CODE_COMPILER_FAILED)
        self.assertEqual(warning.severity, "warning")
        self.assertEqual(warning.message, "a hint")

    def test_the_adapter_reports_a_timeout(self) -> None:
        self.scenario(TYPCAST_FAKE_SLEEP="2")
        with self.assertRaises(CompileError) as caught:
            compile_pdf(
                build_document(),
                config=CompileConfig(typst_path=self.fake, timeout_seconds=0.25),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_TIMEOUT)
        self.assertEqual(diagnostic.details["timeout_ms"], 250)

    def test_the_adapter_reports_an_invalid_output(self) -> None:
        self.scenario(TYPCAST_FAKE_OUTPUT="not a pdf")
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_INVALID_OUTPUT)

    def test_the_adapter_reports_an_empty_output(self) -> None:
        self.scenario(TYPCAST_FAKE_OUTPUT="empty")
        with self.assertRaises(CompileError) as caught:
            compile_pdf(build_document(), config=CompileConfig(typst_path=self.fake))
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_COMPILER_INVALID_OUTPUT)

    def test_the_adapter_validates_the_document_again(self) -> None:
        document = build_document(
            modules=(Module(path="modules/a.typ", alias="x"), Module(path="modules/b.typ", alias="x"))
        )
        with self.assertRaises(ValidationError):
            compile_pdf(document, config=CompileConfig(typst_path=self.fake))

    def test_the_adapter_rejects_an_invalid_timeout(self) -> None:
        with self.assertRaises(ConfigError) as caught:
            CompileConfig(timeout_seconds=0)
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_TIMEOUT)
        self.assertEqual(diagnostic.path, "/timeout_seconds")

    def test_the_adapter_rejects_a_configuration_of_another_type(self) -> None:
        with self.assertRaises(ApiUsageError) as caught:
            compile_pdf(build_document(), config={"typst_path": str(self.fake)})  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_ARGUMENT)
        self.assertEqual(diagnostic.path, "/config")

    def test_the_adapter_rejects_an_output_path_of_another_type(self) -> None:
        with self.assertRaises(ApiUsageError) as caught:
            compile_pdf(build_document(), 42, CompileConfig(typst_path=self.fake))  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_ARGUMENT)
        self.assertEqual(diagnostic.path, "/output_path")


if __name__ == "__main__":
    unittest.main()
