"""The metadata of the Python package.

The manifest of the package is the single source of truth of its metadata.
The builder reads `pyproject.toml` and writes the metadata of the wheel and
of the source distribution from it, so that the two artifacts and the manifest
never disagree.

The metadata follows the core metadata of the Python packaging authority:

- `Metadata-Version` is 2.4, the version that carries the license expression
  and the license files.
- `License-Expression` names the license of the package.
- `License-File` names every file of the license. The name is relative to the
  `licenses` directory of the metadata of the distribution, where the file
  sits.
- The description of the package is the readme of the repository, and the
  content type names its format.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from typcast_packaging.errors import PackagingError

# The version of the core metadata that the builder writes.
METADATA_VERSION = "2.4"

# The content type of the readme of the repository.
MARKDOWN_CONTENT_TYPE = "text/markdown"


def read_project(manifest: Path) -> dict[str, Any]:
    """Returns the project table of a `pyproject.toml` file.

    The function reads the manifest with the parser of the standard library,
    so that the build needs no third-party tool and no network access.
    """
    if not manifest.is_file():
        raise PackagingError(f"the manifest is not found: {manifest}")
    try:
        with manifest.open("rb") as handle:
            document = tomllib.load(handle)
    except tomllib.TOMLDecodeError as error:
        raise PackagingError(f"the manifest is not valid TOML: {manifest}") from error
    project = document.get("project")
    if not isinstance(project, dict):
        raise PackagingError(f"the manifest holds no project table: {manifest}")
    for field in ("name", "version"):
        if not isinstance(project.get(field), str) or not project[field]:
            raise PackagingError(
                f"the project table holds no {field}: {manifest}"
            )
    return project


def metadata_text(
    project: dict[str, Any],
    readme: str | None = None,
    license_files: list[str] | None = None,
) -> str:
    """Returns the metadata of the Python package.

    The `readme` is the text of the readme of the package, and the
    `license_files` are the names of the files of the license. The metadata
    ends with the description of the package, so that the text of the readme
    is the body of the metadata.
    """
    lines = [
        f"Metadata-Version: {METADATA_VERSION}",
        f"Name: {project['name']}",
        f"Version: {project['version']}",
    ]
    summary = project.get("description")
    if isinstance(summary, str) and summary:
        lines.append(f"Summary: {summary}")
    requires_python = project.get("requires-python")
    if isinstance(requires_python, str) and requires_python:
        lines.append(f"Requires-Python: {requires_python}")
    license_expression = project.get("license")
    if isinstance(license_expression, str) and license_expression:
        lines.append(f"License-Expression: {license_expression}")
    for name in license_files or []:
        lines.append(f"License-File: {name}")
    _append_people(lines, project, "authors", "Author-email", "Author")
    _append_people(lines, project, "maintainers", "Maintainer-email", "Maintainer")
    keywords = project.get("keywords")
    if isinstance(keywords, list) and keywords:
        lines.append("Keywords: " + ",".join(str(word) for word in keywords))
    for classifier in project.get("classifiers", []) or []:
        lines.append(f"Classifier: {classifier}")
    urls = project.get("urls")
    if isinstance(urls, dict):
        for label, url in urls.items():
            lines.append(f"Project-URL: {label}, {url}")
    for dependency in project.get("dependencies", []) or []:
        lines.append(f"Requires-Dist: {dependency}")
    if readme is not None:
        lines.append(f"Description-Content-Type: {MARKDOWN_CONTENT_TYPE}")
    text = "\n".join(lines) + "\n"
    if readme is not None:
        text += "\n" + readme
    return text


def wheel_text(generator: str) -> str:
    """Returns the metadata of the wheel file.

    The package is pure Python and works with every version of Python 3, so
    the tag of the wheel is `py3-none-any`.
    """
    return (
        "Wheel-Version: 1.0\n"
        f"Generator: {generator}\n"
        "Root-Is-Purelib: true\n"
        "Tag: py3-none-any\n"
    )


def _append_people(
    lines: list[str],
    project: dict[str, Any],
    field: str,
    email_key: str,
    name_key: str,
) -> None:
    """Appends the authors or the maintainers of the package."""
    people = project.get(field)
    if not isinstance(people, list):
        return
    for person in people:
        if not isinstance(person, dict):
            continue
        name = person.get("name")
        email = person.get("email")
        if isinstance(email, str) and email:
            if isinstance(name, str) and name:
                lines.append(f"{email_key}: {name} <{email}>")
            else:
                lines.append(f"{email_key}: {email}")
        elif isinstance(name, str) and name:
            lines.append(f"{name_key}: {name}")
