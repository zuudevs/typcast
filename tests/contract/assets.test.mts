/**
 * Cross-language contract checks for the asset layer.
 *
 * The shared fixtures under `tests/fixtures/assets/` are the single source of
 * truth of the contract. This runner reads the asset manifest and checks that
 * the TypeScript SDK:
 *
 * - resolves every file that a case names, with the path, the kind, and the
 *   size that the manifest holds,
 * - reports the diagnostic that the manifest holds for a case that must fail,
 * - resolves a path that two nodes name once.
 *
 * The Python runner `tests/contract/test_assets.py` reads the same manifest
 * and the same files, so a drift in either SDK fails one of the two contract
 * targets.
 */

import {
  copyFileSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, sep } from "node:path";
import { fileURLToPath } from "node:url";

import {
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
  resolveAssets,
} from "../../packages/typescript/lib/src/index.js";
import type { Block } from "../../packages/typescript/lib/src/index.js";

const MANIFEST_NAME = "manifest.json";
const ASSETS_DIRECTORY = "assets";

interface FileEntry {
  readonly path: string;
  readonly size: number;
}

interface Reference {
  readonly path: string;
  readonly kind: "image" | "module";
}

interface AssetEntry {
  readonly path: string;
  readonly kind: "image" | "module";
  readonly size: number;
}

interface ErrorEntry {
  readonly code: string;
  readonly path: string | null;
  readonly message: string;
  readonly details: Readonly<Record<string, unknown>>;
}

interface Case {
  readonly name: string;
  readonly references: readonly Reference[];
  readonly assets?: readonly AssetEntry[];
  readonly error?: ErrorEntry;
}

interface Manifest {
  readonly root: string;
  readonly files: readonly FileEntry[];
  readonly cases: readonly Case[];
}

function hasManifest(directory: string): boolean {
  try {
    readFileSync(join(directory, MANIFEST_NAME), "utf-8");
    return true;
  } catch {
    return false;
  }
}

function findFixtureRoot(): string {
  const candidates: string[] = [];
  const runfiles = process.env["RUNFILES_DIR"];
  const workspace = process.env["TEST_WORKSPACE"] ?? "_main";
  if (runfiles !== undefined) {
    candidates.push(join(runfiles, workspace, "tests", "fixtures"));
    candidates.push(join(runfiles, "tests", "fixtures"));
  }
  let current = dirname(fileURLToPath(import.meta.url));
  for (;;) {
    candidates.push(join(current, "tests", "fixtures"));
    const parent = dirname(current);
    if (parent === current) {
      break;
    }
    current = parent;
  }
  candidates.push(join(process.cwd(), "tests", "fixtures"));
  for (const candidate of candidates) {
    if (hasManifest(join(candidate, ASSETS_DIRECTORY))) {
      return candidate;
    }
  }
  throw new Error("asset fixtures not found; run the target through Bazel");
}

function loadManifest(root: string): Manifest {
  const text = readFileSync(
    join(root, ASSETS_DIRECTORY, MANIFEST_NAME),
    "utf-8",
  );
  const value: unknown = JSON.parse(text);
  if (typeof value !== "object" || value === null) {
    throw new Error("the asset manifest must be a JSON object");
  }
  return value as Manifest;
}

/** Returns the document that a case of the manifest names. */
function buildDocument(entry: Case): Document {
  const contents: Block[] = [];
  const modules: Module[] = [];
  for (const reference of entry.references) {
    if (reference.kind === "image") {
      contents.push(new Image(reference.path, "A figure"));
    } else {
      modules.push(new Module(reference.path));
    }
  }
  // The model needs at least one block, so the document holds a paragraph
  // after the images. The paragraph keeps the index of every image.
  contents.push(new Paragraph([new Text("Body")]));
  const margin = new Margin(
    new Length(2, "cm"),
    new Length(2, "cm"),
    new Length(2, "cm"),
    new Length(2, "cm"),
  );
  return new Document(
    new Metadata("Title"),
    new Page("a4", "portrait", margin),
    contents,
    modules,
  );
}

/** Returns the files of a directory, relative to the directory. */
function filesOf(directory: string): readonly string[] {
  const found: string[] = [];
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const path = join(directory, entry.name);
    if (entry.isDirectory()) {
      for (const nested of filesOf(path)) {
        found.push(`${entry.name}/${nested}`);
      }
      continue;
    }
    found.push(entry.name);
  }
  return found;
}

/** Copies the files of a directory into another directory as real files. */
function copyFiles(source: string, destination: string): void {
  mkdirSync(destination, { recursive: true });
  for (const relative of filesOf(source)) {
    const segments = relative.split("/");
    const target = join(destination, ...segments);
    mkdirSync(dirname(target), { recursive: true });
    copyFileSync(join(source, ...segments), target);
  }
}

const failures: string[] = [];

function check(condition: boolean, message: string): void {
  if (!condition) {
    failures.push(message);
  }
}

function main(): void {
  const root = findFixtureRoot();
  const manifest = loadManifest(root);
  const sourceRoot = join(root, ASSETS_DIRECTORY, manifest.root);
  // The tree of the runfiles holds a link for every file, so the runner copies
  // the root into a temporary directory. The layer rejects a link that points
  // outside the root, and the copy holds real files. The runner copies the
  // files one by one, because a recursive copy keeps the links of the source
  // on the platforms where the copy does not follow them.
  const temporary = mkdtempSync(join(tmpdir(), "typcast-assets-"));
  const assetRoot = join(temporary, "root");
  copyFiles(sourceRoot, assetRoot);

  const found = filesOf(sourceRoot).map((name) => name.split(sep).join("/")).sort();
  const expected = manifest.files.map((entry) => entry.path).sort();
  check(
    found.join(",") === expected.join(","),
    `the files of the root must match the manifest: ${found.join(",")}`,
  );
  for (const entry of manifest.files) {
    const size = statSync(join(sourceRoot, entry.path)).size;
    check(
      size === entry.size,
      `${entry.path}: the size of the file must match the manifest`,
    );
  }

  for (const entry of manifest.cases) {
    if (entry.assets !== undefined) {
      const plan = resolveAssets(buildDocument(entry), { assetRoot });
      const actual = plan.assets.map((asset) => ({
        path: asset.path,
        kind: asset.kind,
        size: asset.size,
      }));
      check(
        JSON.stringify(actual) === JSON.stringify(entry.assets),
        `${entry.name}: the resolved files must match the manifest: ${JSON.stringify(actual)}`,
      );
      continue;
    }
    if (entry.error === undefined) {
      continue;
    }
    let diagnostic: { code: string; path: string | null; message: string; details: Readonly<Record<string, unknown>> } | null = null;
    try {
      resolveAssets(buildDocument(entry), { assetRoot });
    } catch (error) {
      if (error instanceof AssetError) {
        diagnostic = error.diagnostics[0] ?? null;
      } else {
        failures.push(`${entry.name}: the layer must report an asset error`);
      }
    }
    if (diagnostic === null) {
      failures.push(`${entry.name}: the layer must report a diagnostic`);
      continue;
    }
    check(
      diagnostic.code === entry.error.code,
      `${entry.name}: the code must match, got '${diagnostic.code}'`,
    );
    check(
      diagnostic.path === entry.error.path,
      `${entry.name}: the path must match, got '${diagnostic.path}'`,
    );
    check(
      diagnostic.message === entry.error.message,
      `${entry.name}: the message must match, got '${diagnostic.message}'`,
    );
    check(
      JSON.stringify(diagnostic.details) === JSON.stringify(entry.error.details),
      `${entry.name}: the details must match, got '${JSON.stringify(diagnostic.details)}'`,
    );
  }

  rmSync(temporary, { recursive: true, force: true });

  if (failures.length > 0) {
    for (const failure of failures) {
      console.error(`ERROR ${failure}`);
    }
    console.error(`failures: ${failures.length}`);
    process.exit(1);
    return;
  }
  console.log(`cases: ${manifest.cases.length}`);
  console.log("failures: 0");
}

main();
