"""Unit tests for the asset layer.

The tests cover the asset layer of the Python SDK: the rules of the paths, the
resolution of the asset root, the resolution of the files that a document
names, the copy of the files into a workspace, and the diagnostics that the
layer reports.

Usage:

    bazel test //packages/python/tests:asset_tests
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

import typcast
from typcast import (
    CODE_ASSET_NOT_FOUND,
    CODE_ASSET_SPECIAL_FILE,
    CODE_ASSET_TRAVERSAL,
    CODE_ASSET_UNREADABLE,
    CODE_ASSET_UNSAFE_PATH,
    CODE_INVALID_ASSET_ROOT,
    ApiUsageError,
    AssetConfig,
    AssetError,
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
    resolve_assets,
    stage_assets,
)


def page() -> Page:
    """Returns the page of the test documents."""
    return Page(
        paper="a4",
        orientation="portrait",
        margin=Margin(
            top=Length(2, "cm"),
            right=Length(2, "cm"),
            bottom=Length(2, "cm"),
            left=Length(2, "cm"),
        ),
    )


def document(contents: Any = None, modules: Any = None) -> Document:
    """Returns a document that the model accepts."""
    return Document(
        metadata=Metadata(title="Title"),
        page=page(),
        contents=[Paragraph((Text("Body"),))] if contents is None else contents,
        modules=() if modules is None else modules,
    )


class AssetTests(unittest.TestCase):
    """Checks the resolution of the assets of a document."""

    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "root"
        (self.root / "figures").mkdir(parents=True)
        (self.root / "modules").mkdir(parents=True)
        (self.root / "figures" / "revenue.png").write_bytes(b"figure bytes")
        (self.root / "modules" / "report.typ").write_bytes(b"#let report = 1")

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def config(self) -> AssetConfig:
        """Returns the configuration of the test root."""
        return AssetConfig(asset_root=self.root)

    # -- The rules of the paths ---------------------------------------------

    def test_a_path_holds_no_control_character(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures/a\nb.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNSAFE_PATH)
        self.assertEqual(diagnostic.path, "/contents/0/path")
        self.assertEqual(diagnostic.details["reason"], "control")

    def test_a_path_must_not_be_longer_than_the_limit(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="a" * 1025, alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNREADABLE)
        self.assertEqual(diagnostic.details["limit"], 1024)
        self.assertEqual(diagnostic.details["length"], 1025)

    def test_an_absolute_path_is_rejected(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="/etc/passwd", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNSAFE_PATH)
        self.assertEqual(diagnostic.details["reason"], "absolute")

    def test_a_windows_path_is_rejected(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="C:\\reports\\a.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNSAFE_PATH)
        self.assertEqual(diagnostic.details["reason"], "absolute")

    def test_a_remote_path_is_rejected(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="https://example.com/a.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNSAFE_PATH)
        self.assertEqual(diagnostic.details["reason"], "uri")

    def test_a_traversal_path_is_rejected(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="../secret.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_TRAVERSAL)
        self.assertEqual(diagnostic.details["reason"], "traversal")

    def test_a_dot_segment_is_rejected(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures/./revenue.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNSAFE_PATH)
        self.assertEqual(diagnostic.details["reason"], "dot_segment")

    def test_an_empty_segment_is_rejected(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures//revenue.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNSAFE_PATH)
        self.assertEqual(diagnostic.details["reason"], "empty_segment")

    def test_the_separator_of_windows_is_normalized(self) -> None:
        plan = resolve_assets(
            document([Image(path="figures\\revenue.png", alt="A figure")]),
            self.config(),
        )
        self.assertEqual([asset.path for asset in plan.assets], ["figures/revenue.png"])

    # -- The asset root -----------------------------------------------------

    def test_a_missing_root_is_a_configuration_error(self) -> None:
        with self.assertRaises(ConfigError) as caught:
            resolve_assets(
                document(),
                AssetConfig(asset_root=self.root / "missing"),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_ASSET_ROOT)
        self.assertEqual(diagnostic.path, "/asset_root")
        self.assertEqual(diagnostic.details["reason"], "missing")

    def test_a_root_that_is_a_file_is_a_configuration_error(self) -> None:
        with self.assertRaises(ConfigError) as caught:
            resolve_assets(
                document(),
                AssetConfig(asset_root=self.root / "figures" / "revenue.png"),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_INVALID_ASSET_ROOT)
        self.assertEqual(diagnostic.details["reason"], "not_a_directory")

    def test_a_root_of_another_type_is_an_api_error(self) -> None:
        with self.assertRaises(ApiUsageError) as caught:
            AssetConfig(asset_root=42)  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, "TYPCAST-API-0001")
        self.assertEqual(diagnostic.path, "/asset_root")

    # -- The resolution of the files ----------------------------------------

    def test_the_layer_resolves_the_files_of_the_document(self) -> None:
        plan = resolve_assets(
            document(
                [Image(path="figures/revenue.png", alt="A figure")],
                [Module(path="modules/report.typ")],
            ),
            self.config(),
        )
        self.assertEqual(
            [(asset.path, asset.kind, asset.size) for asset in plan.assets],
            [
                ("figures/revenue.png", "image", 12),
                ("modules/report.typ", "module", 15),
            ],
        )
        self.assertEqual(plan.root, Path(os.path.realpath(self.root)))

    def test_a_path_that_two_nodes_name_is_resolved_once(self) -> None:
        plan = resolve_assets(
            document(
                [
                    Image(path="figures/revenue.png", alt="A figure"),
                    Image(path="figures/revenue.png", alt="The same figure"),
                ]
            ),
            self.config(),
        )
        self.assertEqual(len(plan.assets), 1)

    def test_a_missing_file_is_reported(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures/missing.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_NOT_FOUND)
        self.assertEqual(diagnostic.path, "/contents/0/path")

    def test_a_directory_is_reported(self) -> None:
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_SPECIAL_FILE)

    def test_a_link_that_points_outside_the_root_is_reported(self) -> None:
        outside = Path(self.temporary.name) / "outside.png"
        outside.write_bytes(b"outside")
        link = self.root / "figures" / "outside.png"
        try:
            os.symlink(outside, link)
        except (OSError, NotImplementedError):
            self.skipTest("the host does not allow a symbolic link")
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures/outside.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_TRAVERSAL)
        self.assertEqual(diagnostic.details["reason"], "outside_root")

    def test_a_link_that_stays_inside_the_root_is_accepted(self) -> None:
        link = self.root / "figures" / "copy.png"
        try:
            os.symlink(self.root / "figures" / "revenue.png", link)
        except (OSError, NotImplementedError):
            self.skipTest("the host does not allow a symbolic link")
        plan = resolve_assets(
            document([Image(path="figures/copy.png", alt="A figure")]),
            self.config(),
        )
        self.assertEqual(plan.assets[0].size, 12)

    def test_a_broken_link_is_reported(self) -> None:
        link = self.root / "figures" / "broken.png"
        try:
            os.symlink(self.root / "figures" / "missing.png", link)
        except (OSError, NotImplementedError):
            self.skipTest("the host does not allow a symbolic link")
        with self.assertRaises(AssetError) as caught:
            resolve_assets(
                document([Image(path="figures/broken.png", alt="A figure")]),
                self.config(),
            )
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_NOT_FOUND)

    # -- The copy of the files ----------------------------------------------

    def test_the_workspace_mirrors_the_relative_paths(self) -> None:
        plan = resolve_assets(
            document(
                [Image(path="figures/revenue.png", alt="A figure")],
                [Module(path="modules/report.typ")],
            ),
            self.config(),
        )
        workspace = Path(self.temporary.name) / "workspace"
        staged = stage_assets(plan, workspace)
        self.assertEqual(
            [entry.path for entry in staged],
            ["figures/revenue.png", "modules/report.typ"],
        )
        self.assertEqual(
            (workspace / "figures" / "revenue.png").read_bytes(),
            b"figure bytes",
        )
        self.assertEqual(
            (workspace / "modules" / "report.typ").read_bytes(),
            b"#let report = 1",
        )

    def test_the_workspace_is_created_when_it_is_missing(self) -> None:
        plan = resolve_assets(
            document([Image(path="figures/revenue.png", alt="A figure")]),
            self.config(),
        )
        workspace = Path(self.temporary.name) / "workspace" / "deep"
        stage_assets(plan, workspace)
        self.assertTrue((workspace / "figures" / "revenue.png").is_file())

    def test_the_workspace_holds_only_the_referenced_files(self) -> None:
        plan = resolve_assets(
            document(
                [Image(path="figures/revenue.png", alt="A figure")],
                [Module(path="modules/report.typ")],
            ),
            self.config(),
        )
        workspace = Path(self.temporary.name) / "workspace"
        stage_assets(plan, workspace)
        found = sorted(
            str(path.relative_to(workspace)).replace("\\", "/")
            for path in workspace.rglob("*")
            if path.is_file()
        )
        self.assertEqual(
            found,
            ["figures/revenue.png", "modules/report.typ"],
            "the workspace must hold the referenced files only",
        )

    def test_a_path_that_two_files_of_the_plan_name_is_copied_once(self) -> None:
        plan = resolve_assets(
            document([Image(path="figures/revenue.png", alt="A figure")]),
            self.config(),
        )
        asset = plan.assets[0]
        repeated = typcast.AssetPlan(
            root=plan.root,
            assets=(asset, asset),
        )
        workspace = Path(self.temporary.name) / "workspace"
        staged = stage_assets(repeated, workspace)
        self.assertEqual([entry.path for entry in staged], ["figures/revenue.png"])

    def test_two_sources_for_one_destination_are_reported(self) -> None:
        plan = resolve_assets(
            document([Image(path="figures/revenue.png", alt="A figure")]),
            self.config(),
        )
        asset = plan.assets[0]
        other = typcast.ResolvedAsset(
            path=asset.path,
            source=plan.root / "modules" / "report.typ",
            size=asset.size,
            kind=asset.kind,
        )
        conflicting = typcast.AssetPlan(root=plan.root, assets=(asset, other))
        with self.assertRaises(AssetError) as caught:
            stage_assets(conflicting, Path(self.temporary.name) / "workspace")
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNREADABLE)
        self.assertEqual(diagnostic.details["reason"], "conflict")
        self.assertEqual(diagnostic.details["path"], "figures/revenue.png")

    def test_the_total_size_limit_is_reported(self) -> None:
        plan = resolve_assets(
            document([Image(path="figures/revenue.png", alt="A figure")]),
            self.config(),
        )
        oversized = typcast.AssetPlan(
            root=plan.root,
            assets=(
                typcast.ResolvedAsset(
                    path=plan.assets[0].path,
                    source=plan.assets[0].source,
                    size=524_288_001,
                    kind=plan.assets[0].kind,
                ),
            ),
        )
        with self.assertRaises(AssetError) as caught:
            stage_assets(oversized, Path(self.temporary.name) / "workspace")
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, CODE_ASSET_UNREADABLE)
        self.assertEqual(diagnostic.details["limit"], 524_288_000)

    def test_a_destination_of_another_type_is_an_api_error(self) -> None:
        plan = resolve_assets(document(), self.config())
        with self.assertRaises(ApiUsageError) as caught:
            stage_assets(plan, 42)  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, "TYPCAST-API-0001")
        self.assertEqual(diagnostic.path, "/destination")

    def test_a_plan_of_another_type_is_an_api_error(self) -> None:
        with self.assertRaises(ApiUsageError) as caught:
            stage_assets({}, Path(self.temporary.name))  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, "TYPCAST-API-0001")
        self.assertEqual(diagnostic.path, "/plan")

    def test_a_document_of_another_type_is_an_api_error(self) -> None:
        with self.assertRaises(ApiUsageError) as caught:
            resolve_assets({}, self.config())  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, "TYPCAST-API-0001")
        self.assertEqual(diagnostic.path, "/document")

    def test_a_configuration_of_another_type_is_an_api_error(self) -> None:
        with self.assertRaises(ApiUsageError) as caught:
            resolve_assets(document(), {})  # type: ignore[arg-type]
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic.code, "TYPCAST-API-0001")
        self.assertEqual(diagnostic.path, "/config")


if __name__ == "__main__":
    unittest.main()
