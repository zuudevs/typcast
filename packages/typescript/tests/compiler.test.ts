/**
 * Unit tests for the compiler adapter.
 *
 * The tests use the fake compiler of `tests/compiler/fake_typst.py`, so that
 * they run without a Typst installation. The fake records the arguments and
 * the working directory of the invocation, and the scenario of every case
 * comes from the environment of the test.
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
import { dirname, join, sep } from "node:path";
import { fileURLToPath } from "node:url";

import {
  ApiUsageError,
  CODE_COMPILER_BAD_VERSION,
  CODE_COMPILER_FAILED,
  CODE_COMPILER_INVALID_OUTPUT,
  CODE_COMPILER_NOT_FOUND,
  CODE_COMPILER_TIMEOUT,
  CODE_COMPILER_UNSUPPORTED,
  CODE_INVALID_ARGUMENT,
  CODE_INVALID_ASSET_ROOT,
  CODE_INVALID_COMPILER_PATH,
  CODE_INVALID_TIMEOUT,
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
  compilePdf,
  writePdf,
} from "../lib/src/index.js";
import type { Block, Diagnostic } from "../lib/src/index.js";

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

/** Returns the page of the test documents. */
function page(): Page {
  return new Page(
    "a4",
    "portrait",
    new Margin(
      Length.cm(2.0),
      Length.cm(2.0),
      Length.cm(2.0),
      Length.cm(2.0),
    ),
  );
}

/** Returns a document that the tests compile. */
function document(
  contents: readonly Block[] = [new Paragraph([new Text("Body")])],
  modules: readonly Module[] = [],
): Document {
  return new Document(new Metadata("Title"), page(), contents, modules);
}

/** Returns the error that a call raised, or undefined when it raises none. */
async function raised(
  factory: () => Promise<unknown>,
): Promise<unknown> {
  try {
    await factory();
  } catch (error) {
    return error;
  }
  return undefined;
}

/** Returns the diagnostic of the error that a call raised. */
function diagnosticOf(error: unknown): Diagnostic | undefined {
  if (error instanceof CompileError || error instanceof ConfigError) {
    return error.diagnostics[0];
  }
  return undefined;
}

/** The temporary directory of the tests. */
let temporary = "";

/** The fake compiler of the tests. */
let fake = "";

/** The path of the record of the last invocation of the fake. */
let record = "";

/** Sets the scenario of the fake compiler. */
function scenario(values: Readonly<Record<string, string>>): void {
  for (const name of [
    "TYPCAST_FAKE_VERSION",
    "TYPCAST_FAKE_VERSION_OUTPUT",
    "TYPCAST_FAKE_EXIT_CODE",
    "TYPCAST_FAKE_STDOUT",
    "TYPCAST_FAKE_STDERR",
    "TYPCAST_FAKE_OUTPUT",
    "TYPCAST_FAKE_SLEEP",
  ]) {
    delete process.env[name];
  }
  for (const [name, value] of Object.entries(values)) {
    process.env[name] = value;
  }
}

/** Returns the record of the last invocation of the fake. */
function recorded(): {
  readonly argv: readonly string[];
  readonly cwd: string;
  readonly files: readonly string[];
} {
  return JSON.parse(readFileSync(record, "utf-8")) as {
    readonly argv: readonly string[];
    readonly cwd: string;
    readonly files: readonly string[];
  };
}

async function successTests(): Promise<void> {
  const result = await compilePdf(document(), { typstPath: fake });
  check(result.pdf !== null, "the adapter must return the bytes of the PDF");
  check(
    result.pdf !== null && result.pdf[0] === 0x25 && result.pdf[1] === 0x50,
    "the bytes must start with the header of a PDF",
  );
  checkEqual(result.path, null, "the result must hold no path");
  checkEqual(result.compilerVersion, "0.15.1", "the version must match");
  checkEqual(result.diagnostics.length, 0, "the compilation must hold no warning");
  check(result.durationMs >= 0, "the duration must not be negative");

  const target = join(temporary, "out", "report.pdf");
  const written = await compilePdf(document(), {
    typstPath: fake,
    outputPath: target,
  });
  checkEqual(written.pdf, null, "the result must hold no bytes");
  checkEqual(written.path, target, "the path must match");
  check(existsSync(target), "the PDF must be written");

  const viaWrite = await writePdf(document(), join(temporary, "written.pdf"), {
    typstPath: fake,
  });
  checkEqual(viaWrite.path, join(temporary, "written.pdf"), "the path must match");

  const method = await document().compilePdf({ typstPath: fake });
  check(method.pdf !== null, "the method must return the bytes of the PDF");
  const viaMethod = await document().writePdf(join(temporary, "method.pdf"), {
    typstPath: fake,
  });
  checkEqual(viaMethod.path, join(temporary, "method.pdf"), "the path must match");
}

async function commandTests(): Promise<void> {
  await compilePdf(document(), { typstPath: fake });
  const found = recorded();
  const argv = found.argv;
  checkEqual(argv[0], "compile", "the command must be the compilation");
  check(argv.includes("--root"), "the command must name the root");
  check(argv.includes("--format"), "the command must name the format");
  checkEqual(argv[argv.indexOf("--format") + 1], "pdf", "the format must be pdf");
  check(argv.includes("--diagnostic-format"), "the command must name the format");
  checkEqual(
    argv[argv.indexOf("--diagnostic-format") + 1],
    "short",
    "the diagnostics must be short",
  );
  const root = argv[argv.indexOf("--root") + 1] ?? "";
  checkEqual(argv[argv.length - 2], join(root, "document.typ"), "the input must match");
  checkEqual(argv[argv.length - 1], join(root, "output.pdf"), "the output must match");
  checkEqual(found.cwd, root, "the working directory must be the workspace");
  check(!existsSync(root), "the workspace must be removed");
}

async function assetTests(): Promise<void> {
  const root = join(temporary, "assets");
  mkdirSync(join(root, "figures"), { recursive: true });
  writeFileSync(join(root, "figures", "revenue.png"), "figure");
  const withImage = document([new Image("figures/revenue.png", "A figure")]);
  await compilePdf(withImage, { typstPath: fake, assetRoot: root });
  const files = recorded().files;
  check(files.includes("document.typ"), "the source must be in the workspace");
  check(files.includes("figures/revenue.png"), "the image must be in the workspace");
  check(files.includes("packages/"), "the packages must be in the workspace");
  check(files.includes("package-cache/"), "the cache must be in the workspace");

  const missing = await raised(() => compilePdf(withImage, { typstPath: fake }));
  check(missing instanceof ConfigError, "a missing root must be reported");
  if (missing instanceof ConfigError) {
    const diagnostic = missing.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.code, CODE_INVALID_ASSET_ROOT, "the code must match");
    checkEqual(diagnostic.path, "/asset_root", "the path must match");
  }
}

async function failureTests(): Promise<void> {
  scenario({ TYPCAST_FAKE_EXIT_CODE: "1" });
  const target = join(temporary, "report.pdf");
  const failed = await raised(() =>
    compilePdf(document(), { typstPath: fake, outputPath: target }),
  );
  check(failed instanceof CompileError, "a failure must be reported");
  check(!existsSync(target), "no partial PDF must be left");

  scenario({ TYPCAST_FAKE_EXIT_CODE: "1", TYPCAST_FAKE_STDERR: "boom\n" });
  const raw = await raised(() => compilePdf(document(), { typstPath: fake }));
  const rawDiagnostic = diagnosticOf(raw);
  check(rawDiagnostic !== undefined, "a failure must report a diagnostic");
  if (rawDiagnostic !== undefined) {
    checkEqual(rawDiagnostic.code, CODE_COMPILER_FAILED, "the code must match");
    checkEqual(rawDiagnostic.details["raw"], "boom\n", "the raw output must match");
    checkEqual(rawDiagnostic.location, null, "the location must be empty");
  }

  scenario({
    TYPCAST_FAKE_EXIT_CODE: "1",
    TYPCAST_FAKE_STDERR: "document.typ:3:5: error: unknown variable\n",
  });
  const located = await raised(() => compilePdf(document(), { typstPath: fake }));
  const locatedDiagnostic = diagnosticOf(located);
  check(locatedDiagnostic !== undefined, "a failure must report a diagnostic");
  if (locatedDiagnostic !== undefined) {
    checkEqual(locatedDiagnostic.code, CODE_COMPILER_FAILED, "the code must match");
    checkEqual(locatedDiagnostic.message, "unknown variable", "the message must match");
    checkEqual(
      locatedDiagnostic.location?.file,
      "document.typ",
      "the file of the location must match",
    );
    checkEqual(locatedDiagnostic.location?.line, 3, "the line must match");
    checkEqual(locatedDiagnostic.location?.column, 5, "the column must match");
    checkEqual(locatedDiagnostic.details["exit_code"], 1, "the status must match");
  }

  scenario({ TYPCAST_FAKE_STDERR: "document.typ:1:1: warning: a hint\n" });
  const warned = await compilePdf(document(), { typstPath: fake });
  checkEqual(warned.diagnostics.length, 1, "the warning must be reported");
  checkEqual(warned.diagnostics[0]?.code, CODE_COMPILER_FAILED, "the code must match");
  checkEqual(warned.diagnostics[0]?.severity, "warning", "the severity must match");
  checkEqual(warned.diagnostics[0]?.message, "a hint", "the message must match");

  scenario({ TYPCAST_FAKE_OUTPUT: "not a pdf" });
  const invalid = await raised(() => compilePdf(document(), { typstPath: fake }));
  const invalidDiagnostic = diagnosticOf(invalid);
  check(invalidDiagnostic !== undefined, "an invalid output must be reported");
  if (invalidDiagnostic !== undefined) {
    checkEqual(
      invalidDiagnostic.code,
      CODE_COMPILER_INVALID_OUTPUT,
      "the code must match",
    );
  }

  scenario({ TYPCAST_FAKE_OUTPUT: "empty" });
  const empty = await raised(() => compilePdf(document(), { typstPath: fake }));
  const emptyDiagnostic = diagnosticOf(empty);
  check(emptyDiagnostic !== undefined, "an empty output must be reported");
  if (emptyDiagnostic !== undefined) {
    checkEqual(
      emptyDiagnostic.code,
      CODE_COMPILER_INVALID_OUTPUT,
      "the code must match",
    );
  }
}

async function versionTests(): Promise<void> {
  scenario({ TYPCAST_FAKE_VERSION: "0.14.0" });
  const unsupported = await raised(() => compilePdf(document(), { typstPath: fake }));
  const unsupportedDiagnostic = diagnosticOf(unsupported);
  check(unsupportedDiagnostic !== undefined, "an unsupported version must be reported");
  if (unsupportedDiagnostic !== undefined) {
    checkEqual(
      unsupportedDiagnostic.code,
      CODE_COMPILER_UNSUPPORTED,
      "the code must match",
    );
    checkEqual(unsupportedDiagnostic.details["version"], "0.14.0", "the version must match");
  }

  const allowed = await compilePdf(document(), {
    typstPath: fake,
    allowUnsupportedTypst: true,
  });
  checkEqual(allowed.diagnostics.length, 1, "the warning must be reported");
  checkEqual(
    allowed.diagnostics[0]?.code,
    CODE_COMPILER_UNSUPPORTED,
    "the code must match",
  );
  checkEqual(allowed.diagnostics[0]?.severity, "warning", "the severity must match");
  checkEqual(allowed.compilerVersion, "0.14.0", "the version must match");

  scenario({ TYPCAST_FAKE_VERSION_OUTPUT: "typst without a version" });
  const bad = await raised(() => compilePdf(document(), { typstPath: fake }));
  const badDiagnostic = diagnosticOf(bad);
  check(badDiagnostic !== undefined, "an unreadable version must be reported");
  if (badDiagnostic !== undefined) {
    checkEqual(badDiagnostic.code, CODE_COMPILER_BAD_VERSION, "the code must match");
  }
}

async function timeoutTests(): Promise<void> {
  scenario({ TYPCAST_FAKE_SLEEP: "2" });
  const timedOut = await raised(() =>
    compilePdf(document(), { typstPath: fake, timeoutMs: 250 }),
  );
  const diagnostic = diagnosticOf(timedOut);
  check(diagnostic !== undefined, "a timeout must be reported");
  if (diagnostic !== undefined) {
    checkEqual(diagnostic.code, CODE_COMPILER_TIMEOUT, "the code must match");
    checkEqual(diagnostic.details["timeout_ms"], 250, "the timeout must match");
  }
}

async function apiTests(): Promise<void> {
  const missing = await raised(() =>
    compilePdf(document(), { typstPath: join(temporary, "typst") }),
  );
  const missingDiagnostic = diagnosticOf(missing);
  check(missingDiagnostic !== undefined, "a missing compiler must be reported");
  if (missingDiagnostic !== undefined) {
    checkEqual(missingDiagnostic.code, CODE_COMPILER_NOT_FOUND, "the code must match");
  }

  const directory = await raised(() =>
    compilePdf(document(), { typstPath: temporary }),
  );
  const directoryDiagnostic = diagnosticOf(directory);
  check(directoryDiagnostic !== undefined, "a directory must be reported");
  if (directoryDiagnostic !== undefined) {
    checkEqual(
      directoryDiagnostic.code,
      CODE_INVALID_COMPILER_PATH,
      "the code must match",
    );
    checkEqual(directoryDiagnostic.path, "/typst_path", "the path must match");
  }

  const invalid = await raised(() =>
    compilePdf(document(), { timeoutMs: 0 }),
  );
  const invalidDiagnostic = diagnosticOf(invalid);
  check(invalidDiagnostic !== undefined, "an invalid timeout must be reported");
  if (invalidDiagnostic !== undefined) {
    checkEqual(invalidDiagnostic.code, CODE_INVALID_TIMEOUT, "the code must match");
    checkEqual(invalidDiagnostic.path, "/timeout_ms", "the path must match");
  }

  const wrongType = await raised(() =>
    compilePdf(document(), { timeoutMs: "soon" as never }),
  );
  check(wrongType instanceof ApiUsageError, "a timeout of another type must fail");
  if (wrongType instanceof ApiUsageError) {
    const diagnostic = wrongType.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.code, CODE_INVALID_ARGUMENT, "the code must match");
    checkEqual(diagnostic.path, "/timeout_ms", "the path must match");
  }

  const wrongDocument = await raised(() =>
    compilePdf({} as never, { typstPath: fake }),
  );
  check(wrongDocument instanceof ApiUsageError, "a document of another type must fail");
  if (wrongDocument instanceof ApiUsageError) {
    const diagnostic = wrongDocument.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.path, "/document", "the path must match");
  }

  const wrongOptions = await raised(() =>
    compilePdf(document(), null as never),
  );
  check(wrongOptions instanceof ApiUsageError, "options of another type must fail");
  if (wrongOptions instanceof ApiUsageError) {
    const diagnostic = wrongOptions.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.path, "/config", "the path must match");
  }
}

async function validationTests(): Promise<void> {
  const invalid = document(undefined, [
    new Module("modules/a.typ", "x"),
    new Module("modules/b.typ", "x"),
  ]);
  const error = await raised(() => compilePdf(invalid, { typstPath: fake }));
  check(error instanceof ValidationError, "the document must be validated again");
}

async function main(): Promise<void> {
  temporary = mkdtempSync(join(tmpdir(), "typcast-compiler-test-"));
  record = join(temporary, "record.json");
  process.env["TYPCAST_FAKE_RECORD"] = record;
  fake = findFakeCompiler();
  try {
    await successTests();
    await commandTests();
    await assetTests();
    await failureTests();
    await versionTests();
    await timeoutTests();
    await apiTests();
    await validationTests();
  } finally {
    rmSync(temporary, { recursive: true, force: true });
  }
  if (failures.length > 0) {
    for (const failure of failures) {
      console.error(`ERROR ${failure}`);
    }
    console.error(`failures: ${failures.length}`);
    process.exit(1);
    return;
  }
  console.log("failures: 0");
}

void main();
