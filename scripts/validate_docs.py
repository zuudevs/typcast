"""Repository documentation, requirement, and decision checks.

The script uses the Python standard library only, so the documentation gate
never depends on an SDK installation or on a network fetch. It reports the
problems that the gate in `docs/development/documentation.md` must catch:

- Encoding: UTF-8 without a byte order mark, LF line endings, a final newline.
- Text hygiene: no trailing whitespace, no tabs, no emoji, no replacement
  character, no mojibake.
- Markdown: one level-1 heading, code fences with a language, balanced fences,
  internal links that resolve.
- Requirements: unique IDs, an allowed status, family ranges that match the
  traceability index, and evidence for every implemented requirement.
- Decisions: an ADR index that lists every ADR, links that resolve, and
  supersede relations that point at a known ADR.
- Schema references: every published raw URL uses a path that exists in the
  repository, and no stale publishing domain is left in a current document.
- Schemas: valid JSON, and every relative `$ref` that resolves except the
  references that are documented as open defects.
- Workflows: every action is pinned to a commit SHA, every workflow declares
  its permissions, and no pull request workflow runs with write access or
  reads a secret.
- Governance: the CODEOWNERS file exists, every rule names an owner, and one
  rule covers every path.

Usage:

    python scripts/validate_docs.py [--root PATH] [--bundle PATH]

`--bundle` points at a built schema bundle, for example
`bazel-bin/specs/schemas`. The bundle check is skipped when it is not given.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote

FAMILIES = [
    "PRD", "UC", "AC", "UCR", "ARC", "REPO", "IR", "NODE", "SCH", "API",
    "EMIT", "COMP", "DIAG", "ASSET", "COMPAT", "BUILD", "TEST", "PERF",
    "CI", "REL", "SEC", "DOC", "GOV", "TRACE",
]
ALLOWED_STATUS = {"CONFIRMED", "IMPLEMENTED", "DEFERRED"}
REQUIREMENT_RE = re.compile(r"\b(" + "|".join(FAMILIES) + r")-(\d{3})\b")
DEFINITION_RE = re.compile(r"^\|\s*`?((?:" + "|".join(FAMILIES) + r")-(\d{3}))`?\s*\|")
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
HEADING_RE = re.compile(r"^#\s+")
HEADING_LEVEL_RE = re.compile(r"^(#{1,6})\s+(.*)$")
MOJIBAKE = [
    "\u00c3", "\u00c2", "\u00e2\u20ac\u2122", "\u00e2\u20ac\u0153",
    "\u00e2\u20ac\u009d", "\u00f0\u0178", "\u00ef\u00bf\u00bd",
]
EMOJI_RANGES = [
    (0x1F300, 0x1FAFF), (0x1F000, 0x1F2FF), (0x2600, 0x27BF),
    (0xFE00, 0xFE0F), (0x1F1E6, 0x1F1FF),
]
PLACEHOLDER_MARKERS = ("TODO", "TBD", "FIXME", "XXX", "???")
RAW_URL_RE = re.compile(
    r"https://raw\.githubusercontent\.com/zuudevs/typcast/"
    r"([^/\s`\"'()]+)/specs/schemas/([^\s`\"'()]+)"
)
# The release tag pattern must stay identical to the pattern of the publisher
# (`tools/publish/src/typcast_publish/publisher.py`) and to the pattern of the
# schema contract (`specs/schemas/schema_tests.py`). It matches the whole
# tag, so a suffix such as `v1.0.0-invalid` is not a release tag.
RELEASE_TAG_PATTERN = re.compile(r"^v\d+\.\d+\.\d+$")
OUTPUT_RE = re.compile(r'output\s*=\s*"([^"]+)"')
USES_RE = re.compile(r"^\s*(?:-\s+)?uses:\s*([^\s#]+)", re.M)
COMMIT_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
MERMAID_TYPES = (
    "flowchart", "graph", "sequenceDiagram", "classDiagram", "stateDiagram",
    "erDiagram", "journey", "gantt", "pie", "mindmap", "timeline",
)
FLOWCHART_DIRECTIONS = {"TB", "TD", "BT", "RL", "LR"}

# The Markdown rules of the lint. A table row starts with a pipe and holds at
# least one more pipe.
TABLE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")

# The edge labels of a flowchart are normalized before the statement is read,
# so that the statement is a list of nodes that the edges connect.
FLOW_PIPE_LABEL_RE = re.compile(r"\|[^|]*\|")
FLOW_EDGE_LABEL_RE = re.compile(
    r"\-?\.{1,2}\s*\"[^\"]*\"\s*\.{1,2}->"
    r"|\-?\.{1,2}\s*[^.|>]+\s*\.{1,2}->"
    r"|-{2,}\s+\"[^\"]*\"\s+-{2,}>"
    r"|-{2,}\s+[^-|>]+\s+-{2,}>"
)
FLOW_ARROW_RE = re.compile(r"-->|==>|-\.->|--x\b|--o\b|---")
FLOW_NODE_RE = re.compile(
    r"^(?P<id>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?P<shape>"
    r"\[\[[^\[\]]*\]\]"
    r"|\(\([^()]*\)\)"
    r"|\([^()]*\)"
    r"|\[[^\[\]]*\]"
    r"|\{[^{}]*\}"
    r"|>[^\[\]]*\]"
    r")?$"
)

# The statements of a sequence diagram.
SEQUENCE_PARTICIPANT_RE = re.compile(
    r"^(?:participant|actor)\s+(?P<id>[A-Za-z_][A-Za-z0-9_]*)"
    r"(?:\s+as\s+(?P<label>.+))?$"
)
SEQUENCE_MESSAGE_RE = re.compile(
    r"^(?P<from>[A-Za-z_][A-Za-z0-9_]*)\s*"
    r"(?:-->>|->>|--x|--o|->|-\))\s*"
    r"(?P<to>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?P<text>.+)$"
)
SEQUENCE_NOTE_RE = re.compile(
    r"^note\s+(?:over|left of|right of)\s+(?P<participants>[^:]+):\s*(?P<text>.+)$",
    re.IGNORECASE,
)
SEQUENCE_BLOCKS = {"loop", "alt", "opt", "par", "rect", "critical", "break"}
SEQUENCE_STATEMENTS = {"autonumber", "activate", "deactivate"}

# The historical records of the superseded decisions keep the old domain and
# the old placeholder identifier. They are the only documents that may do so.
LEGACY_DOMAIN_DOCUMENTS = {
    "docs/decisions/ADR-0020-release-artifact-and-response-policy.md",
    "docs/decisions/ADR-0021-schema-bundle-validation.md",
    "docs/decisions/ADR-0022-release-artifacts-schema-distribution-and-response-policy.md",
}

# References that do not resolve yet. Each entry names the defect that tracks
# it. An entry that becomes resolvable is reported so that it is removed.
KNOWN_UNRESOLVED_REFERENCES = {
    "api/types/paper.schema.json": "ADR-0023: generated schema, resolves in the built bundle.",
    "api/types/length.schema.json": "ADR-0023: generated schema, resolves in the built bundle.",
    "api/types/alignment.schema.json": "ADR-0023: generated schema, resolves in the built bundle.",
}


class Report:
    """Collects errors and warnings for one run."""

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def find_root(explicit: str | None) -> Path:
    """Locates the repository root in a checkout and in a Bazel runfiles tree."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).resolve())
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
    candidates.append(Path(__file__).resolve().parents[1])
    for candidate in candidates:
        if (candidate / "docs").is_dir() and (candidate / "README.md").is_file():
            return candidate
    raise SystemExit("repository root not found; pass --root")


def checked_files(root: Path) -> list[Path]:
    """Returns the files that the repository checks read."""
    files = [
        root / "README.md",
        root / "CHANGELOG.md",
        root / "CODE_OF_CONDUCT.md",
        root / "CONTRIBUTING.md",
        root / "SECURITY.md",
        root / "LICENSE",
        root / ".gitattributes",
        root / ".editorconfig",
        root / ".github" / "PULL_REQUEST_TEMPLATE.md",
        root / ".github" / "CODEOWNERS",
    ]
    files.extend(sorted((root / "docs").rglob("*.md")))
    return [path for path in files if path.exists()]


def workflow_files(root: Path) -> list[Path]:
    """Returns the workflow files of the repository."""
    directory = root / ".github" / "workflows"
    if not directory.is_dir():
        return []
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix in (".yml", ".yaml")
    )


def check_encoding(root: Path, files: list[Path], report: Report) -> None:
    for path in files:
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            report.error(f"{rel}: UTF-8 byte order mark")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            report.error(f"{rel}: invalid UTF-8: {exc}")
            continue
        if "\r\n" in text:
            report.error(f"{rel}: CRLF line endings")
        if data and not data.endswith(b"\n"):
            report.error(f"{rel}: missing final newline")
        if "\ufffd" in text:
            report.error(f"{rel}: replacement character")
        for pattern in MOJIBAKE:
            if pattern in text:
                report.error(f"{rel}: mojibake sequence U+{ord(pattern[0]):04X}")
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.rstrip(" \t") != line:
                report.error(f"{rel}:{lineno}: trailing whitespace")
            if "\t" in line:
                report.error(f"{rel}:{lineno}: tab character")
            for char in line:
                code = ord(char)
                if code < 128:
                    continue
                if any(start <= code <= end for start, end in EMOJI_RANGES):
                    report.error(f"{rel}:{lineno}: emoji or dingbat U+{code:04X}")
            if path.suffix == ".md":
                for marker in PLACEHOLDER_MARKERS:
                    if marker in line:
                        report.error(f"{rel}:{lineno}: placeholder marker {marker}")


def check_markdown(root: Path, files: list[Path], report: Report) -> None:
    for path in files:
        if path.suffix != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        if len(HEADING_RE.findall(text)) != 1:
            report.error(f"{rel}: expected exactly one level-1 heading")
        in_fence = False
        fence_language = ""
        fence_start = 0
        for lineno, line in enumerate(text.splitlines(), 1):
            if line.startswith("```"):
                if not in_fence:
                    fence_language = line[3:].strip()
                    fence_start = lineno
                    if not fence_language:
                        report.error(f"{rel}:{lineno}: code fence without a language")
                    in_fence = True
                else:
                    in_fence = False
        if in_fence:
            report.error(f"{rel}:{fence_start}: unclosed code fence")
        for match in LINK_RE.finditer(text):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = unquote(target.split("#", 1)[0])
            if not target:
                continue
            if not (path.parent / target).resolve().exists():
                report.error(f"{rel}: broken link {target}")


def markdown_lines(text: str) -> list[tuple[int, str, bool]]:
    """Returns the lines of a document with the fence state of each line.

    The third value tells whether the line is inside a code fence. A fence
    marker is the line itself.
    """
    result: list[tuple[int, str, bool]] = []
    in_fence = False
    for lineno, line in enumerate(text.splitlines(), 1):
        marker = line.lstrip().startswith("```")
        result.append((lineno, line, in_fence))
        if marker:
            in_fence = not in_fence
    return result


def check_markdown_lint(root: Path, files: list[Path], report: Report) -> int:
    """Checks the structure of the Markdown documents.

    The rules are the ones that a reader and a link checker depend on: one
    title, a heading structure without gaps, blank lines around the blocks,
    one blank line between the blocks, and tables with a consistent shape.
    """
    checked = 0
    for path in files:
        if path.suffix != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = markdown_lines(text)
        content = [line for _, line, in_fence in lines if not in_fence]
        checked += 1

        first_content = next(
            (index for index, line in enumerate(content) if line.strip()),
            None,
        )
        if first_content is None:
            report.error(f"{rel}: the document is empty")
            continue
        if not HEADING_RE.match(content[first_content]):
            report.error(f"{rel}: the document must start with a level-1 heading")

        blank_run = 0
        previous_heading = 0
        for index, line in enumerate(content):
            if not line.strip():
                blank_run += 1
                if blank_run > 1:
                    report.error(
                        f"{rel}:{index + 1}: more than one blank line in a row"
                    )
                continue
            blank_run = 0

            heading = HEADING_LEVEL_RE.match(line)
            if heading:
                level = len(heading.group(1))
                if level > previous_heading + 1:
                    report.error(
                        f"{rel}:{index + 1}: heading level {level} skips level "
                        f"{previous_heading + 1}"
                    )
                previous_heading = level
                if index > 0 and content[index - 1].strip():
                    report.error(
                        f"{rel}:{index + 1}: a heading needs a blank line before it"
                    )
                if index + 1 < len(content) and content[index + 1].strip():
                    report.error(
                        f"{rel}:{index + 1}: a heading needs a blank line after it"
                    )
                continue

            if line.lstrip().startswith("```"):
                if index > 0 and content[index - 1].strip():
                    report.error(
                        f"{rel}:{index + 1}: a code fence needs a blank line before it"
                    )
                continue

            if TABLE_ROW_RE.match(line):
                columns = line.strip().strip("|").count("|") + 1
                if index > 0:
                    previous = content[index - 1]
                    if TABLE_ROW_RE.match(previous):
                        previous_columns = previous.strip().strip("|").count("|") + 1
                        if previous_columns != columns:
                            report.error(
                                f"{rel}:{index + 1}: the table row has "
                                f"{columns} columns, the row above has "
                                f"{previous_columns}"
                            )
    return checked


def check_mermaid(root: Path, files: list[Path], report: Report) -> None:
    for path in files:
        if path.suffix != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        in_mermaid = False
        body: list[str] = []
        start = 0
        for lineno, line in enumerate(lines, 1):
            if line.strip() == "```mermaid":
                in_mermaid = True
                body = []
                start = lineno
                continue
            if in_mermaid and line.strip() == "```":
                in_mermaid = False
                first = body[0].strip() if body else ""
                if not first.startswith(MERMAID_TYPES):
                    report.error(f"{rel}:{start}: Mermaid block does not start with a diagram type")
                if first.count("[") != first.count("]") or first.count('"') % 2:
                    report.error(f"{rel}:{start}: Mermaid block has unbalanced brackets or quotes")
                check_mermaid_diagram(rel, start, body, report)
                continue
            if in_mermaid:
                body.append(line)


def check_mermaid_diagram(
    rel: str,
    start: int,
    body: list[str],
    report: Report,
) -> None:
    """Parses the statements of a Mermaid diagram.

    The parser covers the diagram types that the repository uses: the
    flowchart and the sequence diagram. Every other diagram type keeps the
    structural check of the block.
    """
    entries = [
        (start + 1 + offset, line.strip())
        for offset, line in enumerate(body)
        if line.strip()
    ]
    if not entries:
        report.error(f"{rel}:{start}: the Mermaid block is empty")
        return

    header = entries[0][1]
    if header.startswith(("flowchart", "graph")):
        check_mermaid_flowchart(rel, start, entries, report)
    elif header.startswith("sequenceDiagram"):
        check_mermaid_sequence(rel, start, entries, report)


def check_mermaid_flowchart(
    rel: str,
    start: int,
    entries: list[tuple[int, str]],
    report: Report,
) -> None:
    """Checks the statements of a Mermaid flowchart."""
    header = entries[0][1].split()
    if len(header) != 2 or header[1] not in FLOWCHART_DIRECTIONS:
        report.error(
            f"{rel}:{entries[0][0]}: the flowchart needs a direction: "
            + ", ".join(sorted(FLOWCHART_DIRECTIONS))
        )
        return

    for lineno, statement in entries[1:]:
        normalized = FLOW_EDGE_LABEL_RE.sub("-->", statement)
        normalized = FLOW_PIPE_LABEL_RE.sub("", normalized)
        arrows = FLOW_ARROW_RE.findall(normalized)
        parts = [part.strip() for part in FLOW_ARROW_RE.split(normalized)]
        parts = [part for part in parts if part]
        if not parts:
            report.error(f"{rel}:{lineno}: the flowchart statement is empty")
            continue
        if len(parts) != len(arrows) + 1:
            report.error(
                f"{rel}:{lineno}: the flowchart statement needs an edge between "
                "two nodes"
            )
            continue
        for index, part in enumerate(parts):
            match = FLOW_NODE_RE.match(part)
            if not match:
                kind = "node" if index % 2 == 0 else "edge"
                report.error(
                    f"{rel}:{lineno}: the flowchart {kind} cannot be read: {part}"
                )
                continue
            if index % 2 == 0:
                node_id = match.group("id")
                shape = match.group("shape")
                if shape and shape.count('"') % 2:
                    report.error(
                        f"{rel}:{lineno}: the label of {node_id} has an unbalanced quote"
                    )


def check_mermaid_sequence(
    rel: str,
    start: int,
    entries: list[tuple[int, str]],
    report: Report,
) -> None:
    """Checks the statements of a Mermaid sequence diagram."""
    participants: set[str] = set()
    blocks: list[tuple[int, str]] = []
    for lineno, statement in entries[1:]:
        participant = SEQUENCE_PARTICIPANT_RE.match(statement)
        if participant:
            participants.add(participant.group("id"))
            continue

        message = SEQUENCE_MESSAGE_RE.match(statement)
        if message:
            for role in ("from", "to"):
                name = message.group(role)
                if name not in participants:
                    report.error(
                        f"{rel}:{lineno}: the participant {name} is not declared"
                    )
            continue

        note = SEQUENCE_NOTE_RE.match(statement)
        if note:
            for name in note.group("participants").split(","):
                name = name.strip()
                if name and name not in participants:
                    report.error(
                        f"{rel}:{lineno}: the participant {name} is not declared"
                    )
            continue

        keyword = statement.split()[0].lower()
        if keyword in SEQUENCE_BLOCKS:
            blocks.append((lineno, keyword))
            continue
        if keyword == "else":
            if not blocks or blocks[-1][1] != "alt":
                report.error(f"{rel}:{lineno}: else must be inside an alt block")
            continue
        if keyword == "end":
            if not blocks:
                report.error(f"{rel}:{lineno}: end without a block")
            else:
                blocks.pop()
            continue
        if keyword in SEQUENCE_STATEMENTS:
            continue
        report.error(f"{rel}:{lineno}: the sequence statement cannot be read: {statement}")

    for lineno, block in blocks:
        report.error(f"{rel}:{lineno}: the {block} block is not closed")


def top_level_block(lines: list[str], key: str) -> list[str] | None:
    """Returns the lines of a top-level block, or None when it is absent.

    A block is either a key with indented lines below it or a key with its
    value on the same line.
    """
    for index, line in enumerate(lines):
        if line.startswith((" ", "\t")):
            continue
        stripped = line.strip()
        if not stripped.startswith(key):
            continue
        value = stripped[len(key):].strip()
        if value:
            return [value]
        block: list[str] = []
        for candidate in lines[index + 1:]:
            if candidate.strip() and not candidate.startswith((" ", "\t")):
                break
            block.append(candidate)
        return block
    return None


def is_pull_request_workflow(lines: list[str]) -> bool:
    """Returns whether the workflow runs for pull requests."""
    return any(line.strip() == "pull_request:" for line in lines)


# The contract of the release workflow. The workflow that publishes a release
# reads the identity of the release from the ref that triggered the lane, it
# proves that the ref is a tag before any other job runs, and it keeps every
# context expression out of the scripts.
RELEASE_ENVIRONMENT = "release"
PREFLIGHT_JOB = "preflight"
RELEASE_TAG_VARIABLE = "RELEASE_TAG"
TRIGGER_REF = "github.ref"
TRIGGER_REF_NAME = "github.ref_name"
TRIGGER_REF_TYPE = "github.ref_type"
DISPATCH_INPUT = "inputs.version"
DOCUMENTATION_GATE_TARGET = "//scripts:docs_checks"


def _indent_of(line: str) -> int:
    """Returns the number of spaces that a line is indented with."""
    return len(line) - len(line.lstrip(" "))


def _unquote(value: str) -> str:
    """Returns the value of a scalar without its quotes."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _dedent(block: list[str]) -> list[str]:
    """Returns the lines of a block without their common indentation."""
    widths = [_indent_of(line) for line in block if line.strip()]
    if not widths:
        return []
    width = min(widths)
    return [line[width:] if line.strip() else "" for line in block]


def _read_value(
    lines: list[str],
    index: int,
    value: str,
    indent: int,
) -> tuple[object, int]:
    """Reads the value of a key and returns it with the next index.

    The value is a scalar, a block of scalars, or the node below the key.
    """
    if value in ("|", ">", "|-", ">-", "|+", ">+"):
        block: list[str] = []
        while index < len(lines):
            candidate = lines[index]
            if candidate.strip() and _indent_of(candidate) <= indent:
                break
            block.append(candidate)
            index += 1
        return "\n".join(_dedent(block)), index

    if value:
        return _unquote(value), index

    child = index
    while child < len(lines):
        candidate = lines[child].strip()
        if candidate and not candidate.startswith("#"):
            break
        child += 1
    if child >= len(lines) or _indent_of(lines[child]) <= indent:
        return None, index
    node, index = _read_node(lines, index, _indent_of(lines[child]))
    return node, index


def _read_node(lines: list[str], index: int, indent: int) -> tuple[object, int]:
    """Reads the node of a workflow that starts at the given indentation.

    The parser reads the shapes that the workflows of the repository use: a
    mapping of keys, a list of items, and a block of scalars. It returns the
    node and the index of the line after it.
    """
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped and not stripped.startswith("#"):
            break
        index += 1
    if index >= len(lines) or _indent_of(lines[index]) < indent:
        return None, index

    stripped = lines[index].strip()
    if stripped.startswith("- "):
        items: list[object] = []
        while index < len(lines):
            line = lines[index]
            current = line.strip()
            if not current or current.startswith("#"):
                index += 1
                continue
            if _indent_of(line) != indent or not current.startswith("- "):
                break
            content = current[2:].strip()
            item_indent = indent + 2
            if ":" not in content:
                items.append(_unquote(content))
                index += 1
                continue
            key, _, value = content.partition(":")
            key = key.strip()
            index += 1
            item: dict[str, object] = {}
            parsed, index = _read_value(lines, index, value.strip(), item_indent)
            item[key] = parsed
            rest, index = _read_node(lines, index, item_indent)
            if isinstance(rest, dict):
                item.update(rest)
            items.append(item)
        return items, index

    if ":" not in stripped:
        return _unquote(stripped), index

    mapping: dict[str, object] = {}
    while index < len(lines):
        line = lines[index]
        current = line.strip()
        if not current or current.startswith("#"):
            index += 1
            continue
        line_indent = _indent_of(line)
        if line_indent < indent:
            break
        if line_indent > indent or current.startswith("- "):
            index += 1
            continue
        key, _, value = current.partition(":")
        key = key.strip()
        index += 1
        parsed, index = _read_value(lines, index, value.strip(), indent)
        mapping[key] = parsed
    return mapping, index


def parse_workflow(text: str) -> dict:
    """Reads the structure of a workflow file.

    The parser reads the jobs of the workflow, their needs, their
    environment, and their steps.
    """
    document, _ = _read_node(text.splitlines(), 0, 0)
    if not isinstance(document, dict):
        return {}
    return document


def _mapping(value: object) -> dict:
    """Returns the value when it is a mapping, and an empty mapping otherwise."""
    return value if isinstance(value, dict) else {}


def _scalar(value: object) -> str:
    """Returns the value when it is a string, and an empty string otherwise."""
    return value if isinstance(value, str) else ""


def _strings(value: object) -> list[str]:
    """Returns the value when it is a list of strings, and an empty list otherwise."""
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _steps(job: dict) -> list[dict]:
    """Returns the steps of a job."""
    steps = job.get("steps")
    if not isinstance(steps, list):
        return []
    return [step for step in steps if isinstance(step, dict)]


def _needed_jobs(jobs: dict, name: str) -> set[str]:
    """Returns the jobs that a job needs, directly or indirectly."""
    seen: set[str] = set()
    pending = _strings(_mapping(jobs.get(name)).get("needs"))
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        pending.extend(_strings(_mapping(jobs.get(current)).get("needs")))
    return seen


def _walk_strings(value: object, path: tuple[str, ...]) -> list[tuple[tuple[str, ...], str]]:
    """Returns every string of a structure together with its path."""
    found: list[tuple[tuple[str, ...], str]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            found.extend(_walk_strings(item, path + (str(key),)))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_walk_strings(item, path + (str(index),)))
    elif isinstance(value, str):
        found.append((path, value))
    return found


def _format_path(path: tuple[str, ...]) -> str:
    """Returns the path of a value as a readable name."""
    return ".".join(path)


def _variable_for(environment: dict, expression: str) -> str | None:
    """Returns the variable that holds the value of a context expression."""
    for name, value in environment.items():
        if expression in _scalar(value):
            return name
    return None


def _operand(name: str) -> str:
    """Returns the pattern of a value that a script compares."""
    return rf"\"?\$?\s*{re.escape(name)}\b\"?"


def _compares(script: str, left: str, right: str) -> bool:
    """Returns whether a script compares two values with an equality test."""
    pattern = (
        rf"{_operand(left)}\s*(==|!=)\s*{_operand(right)}"
        rf"|{_operand(right)}\s*(==|!=)\s*{_operand(left)}"
    )
    return re.search(pattern, script) is not None


def is_release_workflow(rel: str, document: dict) -> bool:
    """Returns whether the workflow publishes a release.

    The release workflow is the file that carries the name of the lane, and
    every workflow that uses the protected environment of the release
    publishes and must keep the contract.
    """
    if Path(rel).name in ("release.yml", "release.yaml"):
        return True
    for job in _mapping(document.get("jobs")).values():
        if _scalar(job.get("environment")) == RELEASE_ENVIRONMENT:
            return True
    return False


def check_release_input(rel: str, document: dict, report: Report) -> None:
    """Checks that the manual input reaches the preflight only.

    The input of the manual dispatch may only be compared with the ref of
    the preflight. A checkout, a lock, or an identity that reads the input
    would let a run of the lane name a version that the trigger does not
    name.
    """
    jobs = _mapping(document.get("jobs"))
    preflight = _mapping(jobs.get(PREFLIGHT_JOB))
    allowed: set[tuple[str, ...]] = set()
    steps = preflight.get("steps")
    if isinstance(steps, list):
        for index, step in enumerate(steps):
            if not isinstance(step, dict):
                continue
            for key, value in _mapping(step.get("env")).items():
                if DISPATCH_INPUT in _scalar(value):
                    allowed.add(
                        ("jobs", PREFLIGHT_JOB, "steps", str(index), "env", str(key))
                    )

    for path, value in _walk_strings(document, ()):
        if DISPATCH_INPUT not in value or path in allowed:
            continue
        report.error(
            f"{rel}: the manual input must not reach {_format_path(path)}"
        )


def check_release_preflight(rel: str, jobs: dict, report: Report) -> None:
    """Checks that the preflight proves the identity of the release.

    The preflight reads the type of the ref and the name of the ref, and it
    compares the input of the manual dispatch with the name of the ref. The
    preflight does not repeat the rules of the version, because the version
    check of the repository owns them.
    """
    preflight = _mapping(jobs.get(PREFLIGHT_JOB))
    if not preflight:
        report.error(f"{rel}: the release workflow needs a {PREFLIGHT_JOB} job")
        return

    environment: dict[str, object] = {}
    scripts: list[str] = []
    for step in _steps(preflight):
        environment.update(_mapping(step.get("env")))
        scripts.append(_scalar(step.get("run")))

    ref_type = _variable_for(environment, TRIGGER_REF_TYPE)
    ref_name = _variable_for(environment, TRIGGER_REF_NAME)
    dispatch = _variable_for(environment, DISPATCH_INPUT)
    script = "\n".join(scripts)

    if ref_type is None:
        report.error(f"{rel}: the preflight must read {TRIGGER_REF_TYPE}")
    if ref_name is None:
        report.error(f"{rel}: the preflight must read {TRIGGER_REF_NAME}")
    if dispatch is None:
        report.error(f"{rel}: the preflight must read the manual input")
    if ref_type is not None and not _compares(script, ref_type, "tag"):
        report.error(f"{rel}: the preflight must reject a ref that is not a tag")
    if ref_name is not None and dispatch is not None:
        if not _compares(script, dispatch, ref_name):
            report.error(
                f"{rel}: the preflight must compare the manual input with the ref"
            )


def check_release_scripts(rel: str, jobs: dict, report: Report) -> None:
    """Checks that no script of the release workflow holds a context expression.

    A context expression in a script becomes a part of the command line before
    the shell reads the script. The scripts of the release workflow read the
    context through the environment of the step instead.
    """
    for name, job in jobs.items():
        for step in _steps(job):
            if "${{" in _scalar(step.get("run")):
                report.error(
                    f"{rel}: the script of the job {name} holds a context expression"
                )


def check_release_checkout(rel: str, jobs: dict, report: Report) -> None:
    """Checks that every checkout of the release workflow reads the ref.

    The checkout of a job reads the ref that triggered the lane, so that
    every artifact comes from the ref that the preflight proved.
    """
    for name, job in jobs.items():
        for step in _steps(job):
            if not _scalar(step.get("uses")).startswith("actions/checkout@"):
                continue
            ref = _scalar(_mapping(step.get("with")).get("ref"))
            if TRIGGER_REF not in ref:
                report.error(
                    f"{rel}: the checkout of the job {name} must use {TRIGGER_REF}"
                )
            if DISPATCH_INPUT in ref:
                report.error(
                    f"{rel}: the checkout of the job {name} must not use the manual input"
                )


def check_release_graph(rel: str, jobs: dict, report: Report) -> None:
    """Checks that the jobs of the release workflow wait for the gates.

    Every job except the preflight waits for the preflight, and every job
    that publishes waits for every gate. A job that publishes without the
    gates would publish a release that was never verified.
    """
    if PREFLIGHT_JOB not in jobs:
        return

    publishing = {
        name
        for name, job in jobs.items()
        if _scalar(job.get("environment")) == RELEASE_ENVIRONMENT
    }
    if not publishing:
        report.error(
            f"{rel}: no job publishes through the environment {RELEASE_ENVIRONMENT}"
        )

    gates = set(jobs) - publishing - {PREFLIGHT_JOB}

    for name in sorted(jobs):
        if name == PREFLIGHT_JOB:
            continue
        if PREFLIGHT_JOB not in _needed_jobs(jobs, name):
            report.error(f"{rel}: the job {name} must wait for the {PREFLIGHT_JOB}")

    for name in sorted(publishing):
        needed = _needed_jobs(jobs, name)
        for gate in sorted(gates):
            if gate not in needed:
                report.error(f"{rel}: the job {name} must wait for the gate {gate}")


def check_release_documentation(rel: str, jobs: dict, report: Report) -> None:
    """Checks that the release lane runs the documentation gate.

    The documentation gate is a precondition of the release, and it runs on
    the tagged commit.
    """
    for job in jobs.values():
        for step in _steps(job):
            if DOCUMENTATION_GATE_TARGET in _scalar(step.get("run")):
                return
    report.error(f"{rel}: the release lane must run {DOCUMENTATION_GATE_TARGET}")


def check_release_workflow(rel: str, document: dict, report: Report) -> None:
    """Checks the security contract of the release workflow.

    The contract has seven parts:

    - The identity of the release is the ref that triggered the lane, and the
      manual input names neither the checkout nor the identity nor the lock.
    - A preflight job proves that the ref is a tag and that the manual input
      names the same ref.
    - Every job waits for the preflight, and every publishing job waits for
      every gate.
    - Every script reads the context through the environment, and no context
      expression is written into a script.
    - Every checkout reads the ref that triggered the lane.
    - The lane runs the documentation gate.
    """
    jobs = _mapping(document.get("jobs"))
    environment = _mapping(document.get("env"))

    tag = _scalar(environment.get(RELEASE_TAG_VARIABLE))
    if TRIGGER_REF_NAME not in tag:
        report.error(f"{rel}: the release identity must come from {TRIGGER_REF_NAME}")
    if DISPATCH_INPUT in tag:
        report.error(
            f"{rel}: the release identity must not come from the manual input"
        )

    group = _scalar(_mapping(document.get("concurrency")).get("group"))
    if TRIGGER_REF not in group:
        report.error(f"{rel}: the concurrency group must use {TRIGGER_REF}")
    if DISPATCH_INPUT in group:
        report.error(
            f"{rel}: the concurrency group must not use the manual input"
        )

    check_release_input(rel, document, report)
    check_release_preflight(rel, jobs, report)
    check_release_scripts(rel, jobs, report)
    check_release_checkout(rel, jobs, report)
    check_release_graph(rel, jobs, report)
    check_release_documentation(rel, jobs, report)


def check_workflows(root: Path, files: list[Path], report: Report) -> int:
    """Checks the workflow files of the repository."""
    for path in files:
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()

        if not any(line.startswith("name:") for line in lines):
            report.error(f"{rel}: missing the workflow name")

        if "pull_request_target" in text:
            report.error(f"{rel}: pull_request_target runs the code of a fork")

        for match in USES_RE.finditer(text):
            reference = match.group(1)
            if reference.startswith("./") or reference.startswith("docker://"):
                continue
            if "@" not in reference:
                report.error(f"{rel}: action without a version: {reference}")
                continue
            commit = reference.partition("@")[2]
            if not COMMIT_SHA_RE.match(commit):
                report.error(f"{rel}: action is not pinned to a commit SHA: {reference}")

        permissions = top_level_block(lines, "permissions:")
        if permissions is None:
            report.error(f"{rel}: missing the permissions block")
        elif is_pull_request_workflow(lines):
            writes = [line.strip() for line in permissions if "write" in line]
            if writes:
                report.error(
                    f"{rel}: a pull request workflow grants write access: {writes[0]}"
                )

        if is_pull_request_workflow(lines) and "secrets." in text:
            report.error(f"{rel}: a pull request workflow reads a secret")

        document = parse_workflow(text)
        if is_release_workflow(rel, document):
            check_release_workflow(rel, document, report)

    return len(files)


def requirement_definitions(root: Path, files: list[Path]) -> dict[str, tuple[Path, int, str]]:
    """Returns the requirement definitions outside the traceability index."""
    definitions: dict[str, tuple[Path, int, str]] = {}
    index = root / "docs" / "requirements" / "traceability.md"
    for path in files:
        if path.suffix != ".md" or path == index:
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = DEFINITION_RE.match(line)
            if not match:
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            status = cells[2] if len(cells) > 2 else "MISSING"
            definitions[match.group(1)] = (path, lineno, status)
    return definitions


def check_requirements(root: Path, files: list[Path], report: Report) -> dict[str, str]:
    definitions = requirement_definitions(root, files)
    statuses: dict[str, str] = {}
    for req_id, (path, lineno, status) in sorted(definitions.items()):
        rel = path.relative_to(root).as_posix()
        if status not in ALLOWED_STATUS:
            report.error(f"{rel}:{lineno}: {req_id} has status {status}")
        statuses[req_id] = status

    lines = (root / "docs" / "requirements" / "traceability.md").read_text(encoding="utf-8").splitlines()

    declared: dict[str, tuple[int, int]] = {}
    in_families = False
    for line in lines:
        if line.startswith("## "):
            in_families = line.strip() == "## Requirement families"
            continue
        if not in_families:
            continue
        match = re.match(
            r"^\|\s*([^|]+?)\s*\|\s*`([^`]+)`\s*\|\s*`([A-Z]+)-(\d{3})`\s*to\s*`([A-Z]+)-(\d{3})`",
            line,
        )
        if match:
            declared[match.group(3)] = (int(match.group(4)), int(match.group(6)))

    for family, (low, high) in sorted(declared.items()):
        numbers = sorted(
            int(req_id.split("-")[1])
            for req_id in statuses
            if req_id.startswith(family + "-")
        )
        if not numbers:
            report.error(f"family {family}: declared range {low}-{high} has no requirements")
            continue
        gaps = sorted(set(range(low, high + 1)) - set(numbers))
        outside = sorted(set(numbers) - set(range(low, high + 1)))
        if gaps:
            report.error(f"family {family}: gaps in the declared range: {gaps}")
        if outside:
            report.error(f"family {family}: requirements outside the declared range: {outside}")
        if min(numbers) != low or max(numbers) != high:
            report.error(
                f"family {family}: declared {low}-{high}, actual {min(numbers)}-{max(numbers)}"
            )

    implemented = {req_id for req_id, status in statuses.items() if status == "IMPLEMENTED"}
    evidence: set[str] = set()
    in_evidence = False
    for line in lines:
        if line.startswith("## "):
            in_evidence = line.strip() == "## Implementation evidence"
            continue
        if in_evidence:
            match = DEFINITION_RE.match(line)
            if match:
                evidence.add(match.group(1))
    for req_id in sorted(implemented - evidence):
        report.error(f"{req_id} is IMPLEMENTED but has no implementation evidence")
    for req_id in sorted(evidence - implemented):
        report.error(f"{req_id} has implementation evidence but is not IMPLEMENTED")

    resolved: set[str] = set()
    in_resolved = False
    for line in lines:
        if line.startswith("## "):
            in_resolved = line.strip() == "## Resolved decisions"
            continue
        if in_resolved:
            match = DEFINITION_RE.match(line)
            if match:
                resolved.add(match.group(1))
    for req_id in sorted(resolved - set(statuses)):
        report.error(f"the resolved decisions table lists unknown requirement {req_id}")

    return statuses


def check_decisions(root: Path, report: Report) -> int:
    decision_dir = root / "docs" / "decisions"
    adr_files = sorted(decision_dir.glob("ADR-*.md"))
    statuses: dict[str, str] = {}
    superseded_by: dict[str, str] = {}
    supersedes: dict[str, str] = {}
    for path in adr_files:
        text = path.read_text(encoding="utf-8")
        number = path.name[:8]
        status_match = re.search(r"^Status:\s*(.+)$", text, re.M)
        superseded_match = re.search(r"^Superseded by:\s*(.+)$", text, re.M)
        supersedes_match = re.search(r"^Supersedes:\s*(.+)$", text, re.M)
        if not status_match:
            report.error(f"{path.name}: missing the Status field")
            continue
        statuses[number] = status_match.group(1).strip()
        superseded_by[number] = superseded_match.group(1).strip() if superseded_match else "none"
        supersedes[number] = supersedes_match.group(1).strip() if supersedes_match else "none"

    for path in adr_files:
        number = path.name[:8]
        if number not in statuses:
            continue
        if statuses[number] == "Superseded":
            target = superseded_by[number]
            if target not in statuses:
                report.error(f"{path.name}: superseded but 'Superseded by' is not a known ADR: {target}")
        if superseded_by[number] != "none" and superseded_by[number] not in statuses:
            report.error(f"{path.name}: 'Superseded by' points at an unknown ADR")
        target = supersedes[number]
        if target != "none" and target not in statuses:
            report.error(f"{path.name}: 'Supersedes' points at an unknown ADR: {target}")
        if statuses[number] == "Accepted" and target != "none" and statuses.get(target) != "Superseded":
            report.error(f"{path.name}: supersedes {target}, which is not marked Superseded")

    index_rows: dict[str, tuple[str, str]] = {}
    for line in (decision_dir / "README.md").read_text(encoding="utf-8").splitlines():
        match = re.match(
            r"^\|\s*\[(ADR-\d{4})\]\(([^)]+)\)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$",
            line,
        )
        if match:
            index_rows[match.group(1)] = (match.group(2), match.group(4).strip())
    for number in sorted(statuses):
        if number not in index_rows:
            report.error(f"{number}: missing from the ADR index")
    for number, (target, index_status) in sorted(index_rows.items()):
        if number not in statuses:
            report.error(f"the ADR index lists unknown ADR {number}")
            continue
        if not (decision_dir / target).exists():
            report.error(f"the ADR index link does not resolve: {target}")
        file_status = statuses[number]
        if file_status == "Accepted" and index_status != "Accepted":
            report.error(f"{number}: index status {index_status} does not match the file status")
        if file_status == "Superseded" and index_status != f"Superseded by {superseded_by[number]}":
            report.error(f"{number}: index status {index_status} does not name the superseding ADR")
    return len(adr_files)


def known_schema_paths(root: Path) -> set[str]:
    """Returns the schema paths relative to `specs/schemas`."""
    schema_root = root / "specs" / "schemas"
    paths = {
        path.relative_to(schema_root).as_posix()
        for path in schema_root.rglob("*")
        if path.is_file()
    }
    build_file = schema_root / "BUILD.bazel"
    if build_file.exists():
        for match in OUTPUT_RE.finditer(build_file.read_text(encoding="utf-8")):
            paths.add(match.group(1))
    return paths


def check_schema_references(root: Path, files: list[Path], report: Report) -> int:
    paths = known_schema_paths(root)
    urls: set[tuple[str, str]] = set()
    for path in files:
        if path.suffix != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for match in RAW_URL_RE.finditer(line):
                version, schema_path = match.group(1), match.group(2)
                urls.add((version, schema_path))
                if schema_path == "<SCHEMA_FILE>":
                    continue
                if schema_path not in paths:
                    report.error(f"{rel}:{lineno}: raw URL path is not a repository path: {schema_path}")
                if version.startswith("v") and not RELEASE_TAG_PATTERN.match(version):
                    report.error(f"{rel}:{lineno}: raw URL version is not a release tag: {version}")
        if rel in LEGACY_DOMAIN_DOCUMENTS:
            continue
        text = path.read_text(encoding="utf-8")
        if "schemas.typcast.dev" in text:
            report.error(f"{rel}: stale schemas.typcast.dev reference")
        if "typcast.local" in text:
            report.error(f"{rel}: stale typcast.local placeholder reference")
    return len(urls)


def collect_references(document: object) -> list[str]:
    if isinstance(document, dict):
        references: list[str] = []
        for key, value in document.items():
            if key == "$ref" and isinstance(value, str):
                references.append(value)
            else:
                references.extend(collect_references(value))
        return references
    if isinstance(document, list):
        references = []
        for value in document:
            references.extend(collect_references(value))
        return references
    return []


def check_schema_files(root: Path, bundle: Path | None, report: Report) -> int:
    schema_root = root / "specs" / "schemas"
    checked = 0
    for path in sorted(schema_root.rglob("*.json")):
        rel = path.relative_to(root).as_posix()
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            report.error(f"{rel}: invalid JSON: {exc}")
            continue
        checked += 1
        for reference in collect_references(document):
            if reference.startswith(("#", "http://", "https://")):
                continue
            target = (path.parent / reference).resolve()
            relative = target.relative_to(schema_root.resolve()).as_posix() \
                if target.is_relative_to(schema_root.resolve()) else target.name
            if not target.exists():
                if relative not in KNOWN_UNRESOLVED_REFERENCES:
                    report.error(f"{rel}: unresolved reference {reference}")
            elif relative in KNOWN_UNRESOLVED_REFERENCES:
                report.warn(f"{rel}: reference {reference} resolves; remove its known-gap entry")

    if bundle is not None and bundle.exists():
        bundle_root = bundle.resolve()
        published = known_schema_paths(root)
        for path in sorted(bundle.rglob("*.json")):
            # A build directory also holds the runfiles tree of the bundle
            # test and the outputs of rules that no longer exist. Those copies
            # are not bundle files.
            if any(part.endswith(".runfiles") for part in path.relative_to(bundle).parts):
                continue
            rel = path.relative_to(bundle).as_posix()
            if rel not in published:
                report.warn(f"bundle {rel}: not a published schema path; ignored")
                continue
            try:
                document = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                report.error(f"bundle {rel}: invalid JSON: {exc}")
                continue
            checked += 1
            for reference in collect_references(document):
                if reference.startswith(("#", "http://", "https://")):
                    continue
                target = (path.parent / reference).resolve()
                if target.exists():
                    continue
                try:
                    relative = target.relative_to(bundle_root).as_posix()
                except ValueError:
                    relative = target.name
                if relative in KNOWN_UNRESOLVED_REFERENCES:
                    report.warn(
                        f"bundle {rel}: reference {reference} is a known gap: "
                        f"{KNOWN_UNRESOLVED_REFERENCES[relative]}"
                    )
                else:
                    report.error(f"bundle {rel}: unresolved reference {reference}")
    return checked


def external_links(root: Path, files: list[Path]) -> list[tuple[str, str]]:
    """Returns the external links of the documents: the URL and its file."""
    links: dict[str, str] = {}
    for path in files:
        if path.suffix != ".md":
            continue
        rel = path.relative_to(root).as_posix()
        for match in LINK_RE.finditer(path.read_text(encoding="utf-8")):
            target = match.group(1).strip()
            if not target.startswith(("http://", "https://")):
                continue
            url = target.split("#", 1)[0]
            if url:
                links.setdefault(url, rel)
    return sorted(links.items())


def check_codeowners(root: Path, report: Report) -> int:
    """Checks the CODEOWNERS file of the repository.

    Every rule needs a pattern and at least one owner, and one rule must
    cover every path of the repository.
    """
    path = root / ".github" / "CODEOWNERS"
    if not path.is_file():
        report.error(".github/CODEOWNERS: the file is missing")
        return 0

    owners = 0
    covers_everything = False
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        parts = text.split()
        if len(parts) < 2:
            report.error(
                f".github/CODEOWNERS:{lineno}: a rule needs a pattern and an owner"
            )
            continue
        pattern, rule_owners = parts[0], parts[1:]
        for owner in rule_owners:
            if not owner.startswith("@"):
                report.error(
                    f".github/CODEOWNERS:{lineno}: the owner {owner} does not start with @"
                )
        if pattern == "*":
            covers_everything = True
        owners += len(rule_owners)

    if not covers_everything:
        report.error(".github/CODEOWNERS: no rule covers every path")
    return owners


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=None, help="repository root")
    parser.add_argument("--bundle", default=None, help="built schema bundle directory")
    args = parser.parse_args(argv)

    root = find_root(args.root)
    bundle = None
    if args.bundle:
        bundle = Path(args.bundle)
        if not bundle.is_absolute():
            bundle = (root / bundle).resolve()

    report = Report()
    files = checked_files(root)
    workflows = workflow_files(root)
    check_encoding(root, files + workflows, report)
    check_markdown(root, files, report)
    lint = check_markdown_lint(root, files, report)
    check_mermaid(root, files, report)
    statuses = check_requirements(root, files, report)
    decisions = check_decisions(root, report)
    urls = check_schema_references(root, files, report)
    schemas = check_schema_files(root, bundle, report)
    workflow_count = check_workflows(root, workflows, report)
    codeowners = check_codeowners(root, report)

    print(f"files checked: {len(files)}")
    print(f"markdown files linted: {lint}")
    print(f"requirements: {len(statuses)} {dict(sorted(Counter(statuses.values()).items()))}")
    print(f"decisions: {decisions}")
    print(f"raw URLs: {urls}")
    print(f"schema files: {schemas}")
    print(f"workflows checked: {workflow_count}")
    print(f"code owners: {codeowners}")
    print(f"errors: {len(report.errors)}")
    for error in report.errors:
        print(f"ERROR {error}")
    print(f"warnings: {len(report.warnings)}")
    for warning in report.warnings:
        print(f"WARN {warning}")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
