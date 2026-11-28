/**
 * Cross-language contract checks for the compiler adapter.
 *
 * The shared fixture under `tests/fixtures/compiler/` is the single source of
 * truth of the contract. This runner reads the manifest and checks that the
 * TypeScript SDK:
 *
 * - compiles a document with the fake compiler and reports the version,
 * - reports the diagnostic that the manifest holds for a case that must fail,
 * - reports the warning that the manifest holds for a case that warns,
 * - invokes the compiler with the documented command,
 * - copies the assets into the workspace and removes the workspace.
 *
 * The Python runner `tests/contract/test_compiler.py` reads the same manifest
 * and the same fake compiler, so a drift in either SDK fails one of the two
 * contract targets.
 */

import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { basename, dirname, join, sep } from "node:path";
import { fileURLToPath } from "node:url";

import {
  CompileError,
  ConfigError,
  Document,
  Image,
  Length,
  Margin,
  Metadata,
  Page,
  Paragraph,
  Text,
  compilePdf,
} from "../../packages/typescript/lib/src/index.js";
import type { Block, Diagnostic } from "../../packages/typescript/lib/src/index.js";

interface Expected {
  readonly code: string;
  readonly path: string | null;
  readonly severity: string;
  readonly message?: string;
  readonly location?: Readonly<Record<string, unknown>>;
}

interface Case {
  readonly name: string;
  readonly environment: Readonly<Record<string, string>>;
  readonly image?: string;
  readonly asset_root?: boolean;
  readonly allow_unsupported?: boolean;
  readonly compiler?: string;
  readonly timeout_ms?: number;
  readonly version?: string;
  readonly error?: Expected;
  readonly warning?: Expected;
  readonly workspace_files?: readonly string[];
}

interface Command {
  readonly root_flag: string;
  readonly cache_flag: string;
  readonly flags: readonly (readonly [string, string])[];
  readonly document_name: string;
  readonly output_name: string;
}

interface Manifest {
  readonly command: Command;
  readonly workspace: { readonly files: readonly string[] };
  readonly cases: readonly Case[];
}

interface Invocation {
  readonly argv: readonly string[];
  readonly cwd: string;
  readonly files: readonly string[];
}

const FAKE_VARIABLES = [
  "TYPCAST_FAKE_VERSION",
  "TYPCAST_FAKE_VERSION_OUTPUT",
  "TYPCAST_FAKE_EXIT_CODE",
  "TYPCAST_FAKE_STDOUT",
  "TYPCAST_FAKE_STDERR",
  "TYPCAST_FAKE_OUTPUT",
  "TYPCAST_FAKE_SLEEP",
];

const failures: string[] = [];

function check(condition: boolean, message: string): void {
  if (!condition) {
    failures.push(message);
  }
}

function checkEqual(actual: unknown, expected: unknown, message: string): void {
  if (actual !== expected) {
    failures.push(`${message}: expected ${String(expected)}, got ${String(actual)}`);
  }
}

/** Returns the names that the fake compiler can have. */
function fakeNames(): readonly string[] {
  if (process.platform === "win32") {
    return ["fake_typst.exe", "fake_typst"];
  }
  return ["fake_typst", "fake_typst.exe"];
}

/**
 * Returns the path of a runfile, or null when the manifest holds none.
 *
 * The launcher of the test on Windows keeps the runfiles in a manifest and
 * builds no tree of them, so a test reads the manifest to find a file of the
 * runfiles.
 */
function manifestLookup(key: string): string | null {
  const manifest = process.env["RUNFILES_MANIFEST_FILE"];
  if (manifest === undefined || !existsSync(manifest)) {
    return null;
  }
  for (const line of readFileSync(manifest, "utf-8").split(/\r?\n/)) {
    const separator = line.indexOf(" ");
    if (separator < 0) {
      continue;
    }
    if (line.slice(0, separator) === key) {
      return line.slice(separator + 1);
    }
  }
  return null;
}

/** Locates the fake compiler in a runfiles tree or in a checkout. */
function findFakeCompiler(): string {
  const workspace = process.env["TEST_WORKSPACE"] ?? "_main";
  const names = fakeNames();
  const candidates: string[] = [];
  for (const name of names) {
    const found = manifestLookup(`${workspace}/tests/compiler/${name}`);
    if (found !== null) {
      candidates.push(found);
    }
  }
  const runfiles = process.env["RUNFILES_DIR"] ?? process.env["TEST_SRCDIR"];
  if (runfiles !== undefined) {
    for (const base of [join(runfiles, workspace), runfiles]) {
      for (const name of names) {
        candidates.push(join(base, "tests", "compiler", name));
      }
    }
  }
  let current = dirname(fileURLToPath(import.meta.url));
  for (;;) {
    for (const name of names) {
      candidates.push(join(current, "tests", "compiler", name));
    }
    const parent = dirname(current);
    if (parent === current) {
      break;
    }
    current = parent;
  }
  for (const name of names) {
    candidates.push(join(process.cwd(), "tests", "compiler", name));
    candidates.push(join(process.cwd(), "bazel-bin", "tests", "compiler", name));
  }
  for (const candidate of candidates) {
    if (existsSync(candidate)) {
      return candidate;
    }
  }
  throw new Error("the fake compiler is not found; run the target through Bazel");
}

/** Locates the manifest of the compiler contract. */
function findManifest(): Manifest {
  const workspace = process.env["TEST_WORKSPACE"] ?? "_main";
  const candidates: string[] = [];
  const found = manifestLookup(`${workspace}/tests/fixtures/compiler/manifest.json`);
  if (found !== null) {
    candidates.push(found);
  }
  const runfiles = process.env["RUNFILES_DIR"] ?? process.env["TEST_SRCDIR"];
  if (runfiles !== undefined) {
    candidates.push(
      join(runfiles, workspace, "tests", "fixtures", "compiler", "manifest.json"),
    );
    candidates.push(join(runfiles, "tests", "fixtures", "compiler", "manifest.json"));
  }
  let current = dirname(fileURLToPath(import.meta.url));
  for (;;) {
    candidates.push(join(current, "tests", "fixtures", "compiler", "manifest.json"));
    const parent = dirname(current);
    if (parent === current) {
      break;
    }
    current = parent;
  }
  candidates.push(
    join(process.cwd(), "tests", "fixtures", "compiler", "manifest.json"),
  );
  candidates.push(
    join(process.cwd(), "bazel-bin", "tests", "fixtures", "compiler", "manifest.json"),
  );
  for (const candidate of candidates) {
    if (!existsSync(candidate)) {
      continue;
    }
    return JSON.parse(readFileSync(candidate, "utf-8")) as Manifest;
  }
  throw new Error("the compiler manifest is not found; run the target through Bazel");
}

/** Returns the document that a case of the manifest names. */
function buildDocument(image: string | undefined): Document {
  const contents: Block[] = [];
  if (image !== undefined) {
    contents.push(new Image(image, "A figure"));
  }
  contents.push(new Paragraph([new Text("Body")]));
  const margin = new Margin(
    new Length(2, "cm"),
    new Length(2, "cm"),
    new Length(2, "cm"),
    new Length(2, "cm"),
  );
  return new Document(new Metadata("Title"), new Page("a4", "portrait", margin), contents);
}

/** Sets the scenario of the fake compiler. */
function scenario(values: Readonly<Record<string, string>>): void {
  for (const name of FAKE_VARIABLES) {
    delete process.env[name];
  }
  for (const [name, value] of Object.entries(values)) {
    process.env[name] = value;
  }
}

async function main(): Promise<void> {
  const fake = findFakeCompiler();
  const manifest = findManifest();
  const temporary = mkdtempSync(join(tmpdir(), "typcast-compiler-contract-"));
  const recordPath = join(temporary, "record.json");
  process.env["TYPCAST_FAKE_RECORD"] = recordPath;

  const compilation = (): Invocation | null => {
    if (!existsSync(recordPath)) {
      return null;
    }
    const found = JSON.parse(readFileSync(recordPath, "utf-8")) as Invocation;
    if (found.argv.length === 0 || found.argv[0] !== "compile") {
      return null;
    }
    return found;
  };

  const checkDiagnostic = (
    name: string,
    diagnostic: Diagnostic,
    expected: Expected,
  ): void => {
    checkEqual(diagnostic.code, expected.code, `${name}: the code`);
    checkEqual(diagnostic.path, expected.path, `${name}: the path`);
    checkEqual(diagnostic.severity, expected.severity, `${name}: the severity`);
    if (expected.message !== undefined) {
      checkEqual(diagnostic.message, expected.message, `${name}: the message`);
    }
    if (expected.location !== undefined) {
      for (const [field, value] of Object.entries(expected.location)) {
        checkEqual(
          diagnostic.location?.[field as "file" | "line" | "column"],
          value,
          `${name}: the ${field}`,
        );
      }
    }
  };

  const checkCommand = (name: string): void => {
    const found = compilation();
    if (found === null) {
      return;
    }
    const command = manifest.command;
    const argv = found.argv;
    checkEqual(argv[0], "compile", `${name}: the command`);
    for (const [flag, value] of command.flags) {
      const index = argv.indexOf(flag);
      check(index >= 0, `${name}: the flag ${flag}`);
      if (index >= 0) {
        checkEqual(argv[index + 1], value, `${name}: the value of ${flag}`);
      }
    }
    const rootIndex = argv.indexOf(command.root_flag);
    check(rootIndex >= 0, `${name}: the root flag`);
    if (rootIndex < 0) {
      return;
    }
    const root = argv[rootIndex + 1] ?? "";
    checkEqual(found.cwd, root, `${name}: the working directory`);
    check(argv.includes(command.cache_flag), `${name}: the cache flag`);
    checkEqual(
      argv[argv.length - 2],
      join(root, command.document_name),
      `${name}: the input`,
    );
    checkEqual(
      argv[argv.length - 1],
      join(root, command.output_name),
      `${name}: the output`,
    );
  };

  const checkWorkspace = (name: string, entry: Case): void => {
    const found = compilation();
    if (found === null) {
      return;
    }
    for (const file of manifest.workspace.files) {
      check(found.files.includes(file), `${name}: the workspace holds ${file}`);
    }
    for (const file of entry.workspace_files ?? []) {
      check(found.files.includes(file), `${name}: the workspace holds ${file}`);
    }
  };

  const checkRemoved = (name: string): void => {
    const found = compilation();
    if (found === null) {
      return;
    }
    check(!existsSync(found.cwd), `${name}: the workspace must be removed`);
  };

  for (const entry of manifest.cases) {
    const name = entry.name;
    scenario(entry.environment);
    const document = buildDocument(entry.image);
    let typstPath: string = fake;
    if (entry.compiler === "missing") {
      typstPath = join(temporary, "missing");
    } else if (entry.compiler === "directory") {
      typstPath = temporary;
    }
    let assetRoot: string | undefined;
    if (entry.asset_root === true) {
      assetRoot = join(temporary, "assets");
      mkdirSync(join(assetRoot, "figures"), { recursive: true });
      writeFileSync(join(assetRoot, "figures", "revenue.png"), "figure");
    }
    const options: {
      typstPath: string;
      assetRoot?: string;
      timeoutMs?: number;
      allowUnsupportedTypst?: boolean;
    } = { typstPath };
    if (assetRoot !== undefined) {
      options.assetRoot = assetRoot;
    }
    if (entry.timeout_ms !== undefined) {
      options.timeoutMs = entry.timeout_ms;
    }
    if (entry.allow_unsupported === true) {
      options.allowUnsupportedTypst = true;
    }

    if (entry.error !== undefined) {
      let raised: unknown;
      try {
        await compilePdf(document, options);
      } catch (error) {
        raised = error;
      }
      if (raised instanceof CompileError || raised instanceof ConfigError) {
        const diagnostic = raised.diagnostics[0];
        if (diagnostic !== undefined) {
          checkDiagnostic(name, diagnostic, entry.error);
        } else {
          failures.push(`${name}: the failure must report a diagnostic`);
        }
      } else {
        failures.push(`${name}: the case must fail`);
      }
      checkCommand(name);
      checkRemoved(name);
      continue;
    }

    const result = await compilePdf(document, options);
    if (entry.version !== undefined) {
      checkEqual(result.compilerVersion, entry.version, `${name}: the version`);
    }
    if (entry.warning !== undefined) {
      checkEqual(result.diagnostics.length, 1, `${name}: the warning count`);
      const diagnostic = result.diagnostics[0];
      if (diagnostic !== undefined) {
        checkDiagnostic(name, diagnostic, entry.warning);
      }
    } else {
      checkEqual(result.diagnostics.length, 0, `${name}: the warning count`);
    }
    checkCommand(name);
    checkWorkspace(name, entry);
    checkRemoved(name);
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

void main();
