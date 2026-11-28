/**
 * Unit tests for the asset layer.
 *
 * The tests cover the asset layer of the TypeScript SDK: the rules of the
 * paths, the resolution of the asset root, the resolution of the files that a
 * document names, the copy of the files into a workspace, and the diagnostics
 * that the layer reports.
 */

import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, sep } from "node:path";

import {
  ApiUsageError,
  AssetError,
  AssetPlan,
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
  resolveAssets,
  stageAssets,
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

/** Returns a document that the model accepts. */
function document(
  contents: readonly Block[] = [new Paragraph([new Text("Body")])],
  modules: readonly Module[] = [],
): Document {
  return new Document(new Metadata("Title"), page(), contents, modules);
}

/** Returns the error that a call raises, or undefined when it raises none. */
function raised(factory: () => unknown): unknown {
  try {
    factory();
  } catch (error) {
    return error;
  }
  return undefined;
}

/** The temporary directory of the tests. */
let temporary = "";

/** The asset root of the tests. */
let root = "";

/** Creates the files of the test root. */
function buildRoot(): void {
  mkdirSync(join(root, "figures"), { recursive: true });
  mkdirSync(join(root, "modules"), { recursive: true });
  writeFileSync(join(root, "figures", "revenue.png"), "figure bytes");
  writeFileSync(join(root, "modules", "report.typ"), "#let report = 1");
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

/** Returns the diagnostic of the error that a call raised. */
function diagnosticOf(error: unknown): Diagnostic | undefined {
  if (error instanceof AssetError) {
    return error.diagnostics[0];
  }
  return undefined;
}

function pathTests(): void {
  const cases: readonly (readonly [string, string, string])[] = [
    ["figures/a\nb.png", "TYPCAST-IO-0003", "control"],
    ["/etc/passwd", "TYPCAST-IO-0003", "absolute"],
    ["C:\\reports\\a.png", "TYPCAST-IO-0003", "absolute"],
    ["https://example.com/a.png", "TYPCAST-IO-0003", "uri"],
    ["../secret.png", "TYPCAST-IO-0002", "traversal"],
    ["figures/./revenue.png", "TYPCAST-IO-0003", "dot_segment"],
    ["figures//revenue.png", "TYPCAST-IO-0003", "empty_segment"],
  ];
  for (const [value, code, reason] of cases) {
    const error = raised(() =>
      resolveAssets(document([new Image(value, "A figure")]), { assetRoot: root }),
    );
    const diagnostic = diagnosticOf(error);
    check(diagnostic !== undefined, `${value}: the layer must report a failure`);
    if (diagnostic === undefined) {
      continue;
    }
    checkEqual(diagnostic.code, code, `${value}: the code must match`);
    checkEqual(diagnostic.path, "/contents/0/path", `${value}: the path must match`);
    checkEqual(diagnostic.details["reason"], reason, `${value}: the reason must match`);
  }

  const long = raised(() =>
    resolveAssets(document([new Image("a".repeat(1025), "A figure")]), {
      assetRoot: root,
    }),
  );
  const longDiagnostic = diagnosticOf(long);
  check(longDiagnostic !== undefined, "a long path must be reported");
  if (longDiagnostic !== undefined) {
    checkEqual(longDiagnostic.code, "TYPCAST-IO-0004", "the code must match");
    checkEqual(longDiagnostic.details["limit"], 1024, "the limit must match");
    checkEqual(longDiagnostic.details["length"], 1025, "the length must match");
  }

  const plan = resolveAssets(
    document([new Image("figures\\revenue.png", "A figure")]),
    { assetRoot: root },
  );
  checkEqual(
    plan.assets.map((asset) => asset.path).join(","),
    "figures/revenue.png",
    "the separator of Windows must be normalized",
  );
}

function rootTests(): void {
  const missing = raised(() => resolveAssets(document(), { assetRoot: join(root, "missing") }));
  check(missing instanceof ConfigError, "a missing root must be reported");
  if (missing instanceof ConfigError) {
    const diagnostic = missing.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.code, "TYPCAST-CONFIG-0001", "the code must match");
    checkEqual(diagnostic.path, "/asset_root", "the path must match");
    checkEqual(diagnostic.details["reason"], "missing", "the reason must match");
  }

  const file = raised(() =>
    resolveAssets(document(), { assetRoot: join(root, "figures", "revenue.png") }),
  );
  check(file instanceof ConfigError, "a root that is a file must be reported");
  if (file instanceof ConfigError) {
    const diagnostic = file.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.details["reason"], "not_a_directory", "the reason must match");
  }

  const invalid = raised(() => resolveAssets(document(), { assetRoot: 42 as never }));
  check(invalid instanceof ApiUsageError, "a root of another type must be reported");
  if (invalid instanceof ApiUsageError) {
    const diagnostic = invalid.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.code, "TYPCAST-API-0001", "the code must match");
    checkEqual(diagnostic.path, "/asset_root", "the path must match");
  }
}

function resolutionTests(): void {
  const plan = resolveAssets(
    document(
      [new Image("figures/revenue.png", "A figure")],
      [new Module("modules/report.typ")],
    ),
    { assetRoot: root },
  );
  checkEqual(
    plan.assets
      .map((asset) => `${asset.path}:${asset.kind}:${asset.size}`)
      .join(","),
    "figures/revenue.png:image:12,modules/report.typ:module:15",
    "the resolved files must match the document",
  );

  const duplicate = resolveAssets(
    document([
      new Image("figures/revenue.png", "A figure"),
      new Image("figures/revenue.png", "The same figure"),
    ]),
    { assetRoot: root },
  );
  checkEqual(duplicate.assets.length, 1, "a path that two nodes name is resolved once");

  const missing = raised(() =>
    resolveAssets(document([new Image("figures/missing.png", "A figure")]), {
      assetRoot: root,
    }),
  );
  const missingDiagnostic = diagnosticOf(missing);
  check(missingDiagnostic !== undefined, "a missing file must be reported");
  if (missingDiagnostic !== undefined) {
    checkEqual(missingDiagnostic.code, "TYPCAST-IO-0001", "the code must match");
    checkEqual(missingDiagnostic.path, "/contents/0/path", "the path must match");
  }

  const directory = raised(() =>
    resolveAssets(document([new Image("figures", "A figure")]), { assetRoot: root }),
  );
  const directoryDiagnostic = diagnosticOf(directory);
  check(directoryDiagnostic !== undefined, "a directory must be reported");
  if (directoryDiagnostic !== undefined) {
    checkEqual(directoryDiagnostic.code, "TYPCAST-IO-0006", "the code must match");
  }
}

function linkTests(): void {
  const outside = join(temporary, "outside.png");
  writeFileSync(outside, "outside");
  const outsideLink = join(root, "figures", "outside.png");
  try {
    symlinkSync(outside, outsideLink);
  } catch {
    console.log("the host does not allow a symbolic link; the link cases are skipped");
    return;
  }
  const error = raised(() =>
    resolveAssets(document([new Image("figures/outside.png", "A figure")]), {
      assetRoot: root,
    }),
  );
  const diagnostic = diagnosticOf(error);
  check(diagnostic !== undefined, "a link outside the root must be reported");
  if (diagnostic !== undefined) {
    checkEqual(diagnostic.code, "TYPCAST-IO-0002", "the code must match");
    checkEqual(diagnostic.details["reason"], "outside_root", "the reason must match");
  }

  const insideLink = join(root, "figures", "copy.png");
  symlinkSync(join(root, "figures", "revenue.png"), insideLink);
  const plan = resolveAssets(
    document([new Image("figures/copy.png", "A figure")]),
    { assetRoot: root },
  );
  checkEqual(plan.assets[0]?.size, 12, "a link inside the root is accepted");

  const brokenLink = join(root, "figures", "broken.png");
  symlinkSync(join(root, "figures", "missing.png"), brokenLink);
  const broken = raised(() =>
    resolveAssets(document([new Image("figures/broken.png", "A figure")]), {
      assetRoot: root,
    }),
  );
  const brokenDiagnostic = diagnosticOf(broken);
  check(brokenDiagnostic !== undefined, "a broken link must be reported");
  if (brokenDiagnostic !== undefined) {
    checkEqual(brokenDiagnostic.code, "TYPCAST-IO-0001", "the code must match");
  }
}

function stagingTests(): void {
  const plan = resolveAssets(
    document(
      [new Image("figures/revenue.png", "A figure")],
      [new Module("modules/report.typ")],
    ),
    { assetRoot: root },
  );
  const workspace = join(temporary, "workspace");
  const staged = stageAssets(plan, workspace);
  checkEqual(
    staged.map((entry) => entry.path).join(","),
    "figures/revenue.png,modules/report.typ",
    "the workspace must mirror the relative paths",
  );
  check(
    existsSync(join(workspace, "figures", "revenue.png")),
    "the image must be copied",
  );
  check(
    existsSync(join(workspace, "modules", "report.typ")),
    "the module must be copied",
  );

  const deep = join(temporary, "workspace", "deep");
  stageAssets(plan, deep);
  check(
    existsSync(join(deep, "figures", "revenue.png")),
    "the workspace must be created when it is missing",
  );

  const only = join(temporary, "only");
  stageAssets(plan, only);
  const found = filesOf(only).map((name) => name.split(sep).join("/")).sort();
  checkEqual(
    found.join(","),
    "figures/revenue.png,modules/report.typ",
    "the workspace must hold the referenced files only",
  );

  const asset = plan.assets[0];
  if (asset !== undefined) {
    const repeated = new AssetPlan(plan.root, [asset, asset]);
    const staged = stageAssets(repeated, join(temporary, "repeated"));
    checkEqual(
      staged.map((entry) => entry.path).join(","),
      "figures/revenue.png",
      "a path that two files of the plan name is copied once",
    );
    const other = {
      path: asset.path,
      source: join(root, "modules", "report.typ"),
      size: asset.size,
      kind: asset.kind,
    };
    const conflicting = new AssetPlan(plan.root, [asset, other]);
    const conflict = raised(() => stageAssets(conflicting, join(temporary, "conflict")));
    const conflictDiagnostic = diagnosticOf(conflict);
    check(conflictDiagnostic !== undefined, "two sources for one destination must be reported");
    if (conflictDiagnostic !== undefined) {
      checkEqual(conflictDiagnostic.code, "TYPCAST-IO-0004", "the code must match");
      checkEqual(
        conflictDiagnostic.details["reason"],
        "conflict",
        "the reason must match",
      );
      checkEqual(
        conflictDiagnostic.details["path"],
        "figures/revenue.png",
        "the path must match",
      );
    }
  }

  const oversized = new AssetPlan(plan.root, [
    {
      path: plan.assets[0]?.path ?? "",
      source: plan.assets[0]?.source ?? "",
      size: 524_288_001,
      kind: "image",
    },
  ]);
  const error = raised(() => stageAssets(oversized, join(temporary, "limits")));
  const diagnostic = diagnosticOf(error);
  check(diagnostic !== undefined, "the total size limit must be reported");
  if (diagnostic !== undefined) {
    checkEqual(diagnostic.code, "TYPCAST-IO-0004", "the code must match");
    checkEqual(diagnostic.details["limit"], 524_288_000, "the limit must match");
  }
}

function apiTests(): void {
  const plan = resolveAssets(document(), { assetRoot: root });
  const destination = raised(() => stageAssets(plan, 42 as never));
  check(destination instanceof ApiUsageError, "a destination of another type must fail");
  if (destination instanceof ApiUsageError) {
    const diagnostic = destination.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.code, "TYPCAST-API-0001", "the code must match");
    checkEqual(diagnostic.path, "/destination", "the path must match");
  }

  const planError = raised(() => stageAssets({} as never, temporary));
  check(planError instanceof ApiUsageError, "a plan of another type must fail");
  if (planError instanceof ApiUsageError) {
    const diagnostic = planError.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.path, "/plan", "the path must match");
  }

  const documentError = raised(() => resolveAssets({} as never, { assetRoot: root }));
  check(documentError instanceof ApiUsageError, "a document of another type must fail");
  if (documentError instanceof ApiUsageError) {
    const diagnostic = documentError.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.path, "/document", "the path must match");
  }

  const configError = raised(() => resolveAssets(document(), null as never));
  check(configError instanceof ApiUsageError, "a configuration of another type must fail");
  if (configError instanceof ApiUsageError) {
    const diagnostic = configError.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.path, "/config", "the path must match");
  }

  const missingRoot = raised(() => resolveAssets(document(), {} as never));
  check(missingRoot instanceof ApiUsageError, "a root that is missing must fail");
  if (missingRoot instanceof ApiUsageError) {
    const diagnostic = missingRoot.diagnostics[0] as Diagnostic;
    checkEqual(diagnostic.path, "/asset_root", "the path must match");
  }
}

function main(): void {
  temporary = mkdtempSync(join(tmpdir(), "typcast-assets-test-"));
  root = join(temporary, "root");
  buildRoot();
  try {
    pathTests();
    rootTests();
    resolutionTests();
    linkTests();
    stagingTests();
    apiTests();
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

main();
