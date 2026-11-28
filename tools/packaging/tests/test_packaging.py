"""The unit tests of the packaging tool.

The tests cover the archives of the artifacts, the metadata of the Python
package, the manifest of the npm package, and the assets of the release. The
tests read no file of the repository and need no network access.
"""

from __future__ import annotations

import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from typcast_packaging.archive import gzip_tar, tar_stream, zip_stream
from typcast_packaging.metadata import metadata_text, read_project, wheel_text
from typcast_packaging.npm_package import build_npm_package, package_name
from typcast_packaging.python_package import (
    build_sdist,
    build_wheel,
    record_text,
    sdist_name,
    wheel_name,
)
from typcast_packaging.release import sbom_document, sha256, write_checksums, write_sbom

# The project table that the tests use.
PROJECT = {
    "name": "typcast",
    "version": "1.2.3",
    "description": "The SDK.",
    "requires-python": ">=3.11",
    "license": "Apache-2.0",
    "authors": [{"name": "The maintainers", "email": "maintainers@example.com"}],
    "maintainers": [{"name": "The maintainers"}],
    "keywords": ["typst"],
    "classifiers": ["Typing :: Typed"],
    "dependencies": [],
    "urls": {"Homepage": "https://example.com"},
}


class ArchiveTest(unittest.TestCase):
    """The tests of the archive writers."""

    def test_two_archives_of_the_same_members_are_identical(self) -> None:
        members = [("b.txt", b"second"), ("a.txt", b"first")]
        self.assertEqual(gzip_tar(members), gzip_tar(members))

    def test_the_member_order_is_sorted(self) -> None:
        archive = tar_stream([("b.txt", b"second"), ("a.txt", b"first")])
        with tarfile.open(fileobj=io.BytesIO(archive)) as opened:
            self.assertEqual(opened.getnames(), ["a.txt", "b.txt"])

    def test_the_member_metadata_is_fixed(self) -> None:
        archive = tar_stream([("a.txt", b"first")])
        with tarfile.open(fileobj=io.BytesIO(archive)) as opened:
            member = opened.getmember("a.txt")
        self.assertEqual(member.mtime, 0)
        self.assertEqual(member.uid, 0)
        self.assertEqual(member.gid, 0)
        self.assertEqual(member.mode, 0o644)

    def test_the_zip_holds_the_members_without_a_timestamp(self) -> None:
        archive = zip_stream([("a.txt", b"first")])
        with zipfile.ZipFile(io.BytesIO(archive)) as opened:
            names = opened.namelist()
            info = opened.getinfo("a.txt")
        self.assertEqual(names, ["a.txt"])
        self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))
        self.assertEqual(info.create_system, 3)


class MetadataTest(unittest.TestCase):
    """The tests of the metadata of the Python package."""

    def test_the_metadata_names_the_package(self) -> None:
        text = metadata_text(PROJECT)
        self.assertIn("Metadata-Version: 2.4\n", text)
        self.assertIn("Name: typcast\n", text)
        self.assertIn("Version: 1.2.3\n", text)
        self.assertIn("License-Expression: Apache-2.0\n", text)
        self.assertIn("Author-email: The maintainers <maintainers@example.com>\n", text)
        self.assertIn("Maintainer: The maintainers\n", text)
        self.assertIn("Project-URL: Homepage, https://example.com\n", text)
        self.assertIn("Classifier: Typing :: Typed\n", text)

    def test_the_readme_becomes_the_description(self) -> None:
        text = metadata_text(PROJECT, "# The package\n")
        self.assertIn("Description-Content-Type: text/markdown\n", text)
        self.assertTrue(text.endswith("\n\n# The package\n"))

    def test_the_wheel_metadata_names_the_tag(self) -> None:
        text = wheel_text("typcast-packaging 1.0")
        self.assertIn("Root-Is-Purelib: true\n", text)
        self.assertIn("Tag: py3-none-any\n", text)

    def test_a_manifest_without_a_project_table_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "pyproject.toml"
            path.write_text("[tool]\n", encoding="utf-8")
            with self.assertRaises(Exception):
                read_project(path)


class PythonPackageTest(unittest.TestCase):
    """The tests of the wheel and of the source distribution."""

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.source = self.root / "typcast" / "__init__.py"
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b'"""The package."""\n')

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_the_wheel_holds_the_package_and_the_metadata(self) -> None:
        output = self.root / "dist"
        name = build_wheel(
            PROJECT,
            [("typcast/__init__.py", self.source)],
            [("LICENSE", b"the license")],
            "# The package\n",
            output,
            "typcast-packaging 1.0",
        )
        self.assertEqual(name, wheel_name(PROJECT))
        with zipfile.ZipFile(output / name) as archive:
            names = archive.namelist()
            metadata = archive.read("typcast-1.2.3.dist-info/METADATA").decode("utf-8")
            license_text = archive.read(
                "typcast-1.2.3.dist-info/licenses/LICENSE"
            ).decode("utf-8")
            record = archive.read("typcast-1.2.3.dist-info/RECORD").decode("utf-8")
        self.assertIn("typcast/__init__.py", names)
        self.assertIn("typcast-1.2.3.dist-info/WHEEL", names)
        self.assertIn("License-File: LICENSE\n", metadata)
        self.assertEqual(license_text, "the license")
        self.assertIn("typcast/__init__.py,sha256=", record)
        self.assertIn("typcast-1.2.3.dist-info/RECORD,,", record)

    def test_the_record_names_every_file(self) -> None:
        members = [("a.txt", b"first"), ("b.txt", b"second")]
        record = record_text(members, "RECORD").decode("utf-8")
        lines = record.strip().split("\n")
        self.assertEqual(len(lines), 3)
        self.assertIn("RECORD,,", lines)
        self.assertIn("a.txt,sha256=", lines[1])
        self.assertIn("b.txt,sha256=", lines[2])
    def test_the_source_distribution_holds_the_layout(self) -> None:
        output = self.root / "dist"
        name = build_sdist(
            PROJECT,
            [("src/typcast/__init__.py", self.source)],
            b"[project]\n",
            [("LICENSE", b"the license")],
            b"# The package\n",
            output,
        )
        self.assertEqual(name, sdist_name(PROJECT))
        with tarfile.open(output / name) as archive:
            names = archive.getnames()
            manifest = archive.extractfile("typcast-1.2.3/pyproject.toml")
            assert manifest is not None
            content = manifest.read()
        self.assertIn("typcast-1.2.3/PKG-INFO", names)
        self.assertIn("typcast-1.2.3/README.md", names)
        self.assertIn("typcast-1.2.3/LICENSE", names)
        self.assertIn("typcast-1.2.3/src/typcast/__init__.py", names)
        self.assertEqual(content, b"[project]\n")


class NpmPackageTest(unittest.TestCase):
    """The tests of the package of the npm SDK."""

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.source = self.root / "lib" / "src" / "index.js"
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(b"export const VERSION = '1.2.3';\n")

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_the_package_holds_the_manifest_without_the_private_flag(self) -> None:
        output = self.root / "dist"
        manifest = {
            "name": "typcast",
            "version": "1.2.3",
            "private": True,
            "type": "module",
        }
        name = build_npm_package(
            manifest,
            [("lib/src/index.js", self.source)],
            [("LICENSE", b"the license")],
            b"# The package\n",
            output,
        )
        self.assertEqual(name, package_name(manifest))
        with tarfile.open(output / name) as archive:
            names = archive.getnames()
            published = json.loads(
                archive.extractfile("package/package.json").read().decode("utf-8")
            )
        self.assertIn("package/lib/src/index.js", names)
        self.assertIn("package/LICENSE", names)
        self.assertIn("package/README.md", names)
        self.assertNotIn("private", published)
        self.assertEqual(published["version"], "1.2.3")


class ReleaseTest(unittest.TestCase):
    """The tests of the assets of the release."""

    def test_the_checksums_name_every_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = root / "first.whl"
            second = root / "second.tgz"
            first.write_bytes(b"first")
            second.write_bytes(b"second")
            output = root / "SHA256SUMS"
            write_checksums([("first.whl", first), ("second.tgz", second)], output)
            text = output.read_text(encoding="utf-8")
            expected = (
                f"{sha256(first)}  first.whl\n{sha256(second)}  second.tgz\n"
            )
        self.assertEqual(text, expected)

    def test_the_bill_of_materials_is_cyclonedx(self) -> None:
        document = sbom_document("1.2.3")
        self.assertEqual(document["bomFormat"], "CycloneDX")
        self.assertEqual(document["specVersion"], "1.6")
        self.assertTrue(str(document["serialNumber"]).startswith("urn:uuid:"))
        self.assertEqual(len(document["components"]), 2)

    def test_the_bill_of_materials_is_the_same_in_two_builds(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first = write_sbom("1.2.3", root / "first.json")
            second = write_sbom("1.2.3", root / "second.json")
            self.assertEqual(first, second)
            self.assertEqual(
                (root / "first.json").read_bytes(),
                (root / "second.json").read_bytes(),
            )


if __name__ == "__main__":
    unittest.main()
