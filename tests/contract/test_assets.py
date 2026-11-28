"""Cross-language contract checks for the asset layer.

The shared fixtures under `tests/fixtures/assets/` are the single source of
truth of the contract. This runner reads the asset manifest and checks that the
Python SDK:

- resolves every file that a case names, with the path, the kind, and the
  size that the manifest holds,
- reports the diagnostic that the manifest holds for a case that must fail,
- resolves a path that two nodes name once.

The TypeScript runner `tests/contract/assets.test.mts` reads the same manifest
and the same files, so a drift in either SDK fails one of the two contract
targets.

Usage:

    bazel test //tests/contract:assets_py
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
    AssetConfig,
    AssetError,
    Document,
    Image,
    Length,
    Margin,
    Metadata,
    Module,
    Page,
    Paragraph,
    Text,
    resolve_assets,
)

MANIFEST_NAME = "manifest.json"
ASSETS_DIRECTORY = "assets"


def find_fixture_root() -> Path:
    """Locates the shared fixtures in a Bazel runfiles tree or in a checkout."""
    candidates: list[Path] = []
    runfiles = os.environ.get("RUNFILES_DIR")
    workspace = os.environ.get("TEST_WORKSPACE")
    if runfiles:
        base = Path(runfiles)
        candidates.append(base)
        if workspace:
            candidates.append(base / workspace)
        candidates.append(base / "_main")
    cwd = Path.cwd()
    candidates.append(cwd)
    if workspace:
        candidates.append(cwd / workspace)
    here = Path(__file__).resolve()
    candidates.extend(here.parents)
    for candidate in candidates:
        directory = candidate / "tests" / "fixtures"
        if (directory / ASSETS_DIRECTORY / MANIFEST_NAME).is_file():
            return directory
    raise SystemExit("asset fixtures not found; run the target through Bazel")


def load_manifest(root: Path) -> dict[str, Any]:
    """Reads the asset manifest."""
    manifest = json.loads(
        (root / ASSETS_DIRECTORY / MANIFEST_NAME).read_text(encoding="utf-8")
    )
    if not isinstance(manifest, dict):
        raise SystemExit("the asset manifest must be a JSON object")
    return manifest


def build_document(case: dict[str, Any]) -> Document:
    """Returns the document that a case of the manifest names."""
    contents = []
    modules = []
    for reference in case["references"]:
        if reference["kind"] == "image":
            contents.append(Image(path=reference["path"], alt="A figure"))
        else:
            modules.append(Module(path=reference["path"]))
    # The model needs at least one block, so the document holds a paragraph
    # after the images. The paragraph keeps the index of every image.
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
        modules=modules,
    )


class AssetFixtureTests(unittest.TestCase):
    """Checks the asset fixtures against the Python SDK."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = find_fixture_root()
        cls.manifest = load_manifest(cls.root)
        cls.source_root = cls.root / ASSETS_DIRECTORY / cls.manifest["root"]
        # The tree of the runfiles holds a link for every file, so the runner
        # copies the root into a temporary directory. The layer rejects a link
        # that points outside the root, and the copy holds real files.
        cls.temporary = tempfile.TemporaryDirectory()
        cls.asset_root = Path(cls.temporary.name) / "root"
        shutil.copytree(cls.source_root, cls.asset_root)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def test_the_manifest_names_every_file_of_the_root(self) -> None:
        found = sorted(
            str(path.relative_to(self.source_root)).replace("\\", "/")
            for path in self.source_root.rglob("*")
            if path.is_file()
        )
        expected = sorted(entry["path"] for entry in self.manifest["files"])
        self.assertEqual(
            found,
            expected,
            "the files of the root must match the manifest",
        )

    def test_the_manifest_holds_the_size_of_every_file(self) -> None:
        for entry in self.manifest["files"]:
            with self.subTest(file=entry["path"]):
                path = self.source_root / entry["path"]
                self.assertEqual(
                    path.stat().st_size,
                    entry["size"],
                    "the size of the file must match the manifest",
                )

    def test_the_layer_resolves_the_files_of_every_case(self) -> None:
        for case in self.manifest["cases"]:
            if "assets" not in case:
                continue
            with self.subTest(case=case["name"]):
                plan = resolve_assets(
                    build_document(case),
                    AssetConfig(asset_root=self.asset_root),
                )
                actual = [
                    {
                        "path": asset.path,
                        "kind": asset.kind,
                        "size": asset.size,
                    }
                    for asset in plan.assets
                ]
                self.assertEqual(
                    actual,
                    case["assets"],
                    "the resolved files must match the manifest",
                )

    def test_the_layer_reports_the_diagnostic_of_every_case(self) -> None:
        for case in self.manifest["cases"]:
            if "error" not in case:
                continue
            with self.subTest(case=case["name"]):
                with self.assertRaises(AssetError) as caught:
                    resolve_assets(
                        build_document(case),
                        AssetConfig(asset_root=self.asset_root),
                    )
                diagnostic = caught.exception.diagnostics[0]
                expected = case["error"]
                self.assertEqual(diagnostic.code, expected["code"])
                self.assertEqual(diagnostic.path, expected["path"])
                self.assertEqual(diagnostic.message, expected["message"])
                self.assertEqual(dict(diagnostic.details), expected["details"])


if __name__ == "__main__":
    unittest.main()
