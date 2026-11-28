/**
 * The compiler adapter of the document IR.
 *
 * The adapter discovers the Typst compiler, checks its version, compiles the
 * emitted source in an isolated workspace, and returns the PDF of the
 * document. The Python SDK applies the same rules in
 * `src/typcast/compiler/adapter.py`, so that both SDKs compile the same
 * document the same way.
 */

import * as fs from "node:fs";
import * as path from "node:path";

import { requireApiInstance, requireApiString } from "../api.js";
import { resolveAssets, stageAssets } from "../assets/index.js";
import { Image } from "../models/blocks.js";
import { Document } from "../models/document.js";
import { emitSource } from "../emitter/emitter.js";
import {
  CODE_COMPILER_BAD_VERSION,
  CODE_COMPILER_FAILED,
  CODE_COMPILER_INVALID_OUTPUT,
  CODE_COMPILER_NOT_FOUND,
  CODE_COMPILER_TIMEOUT,
  CODE_COMPILER_UNSUPPORTED,
  CODE_INVALID_ASSET_ROOT,
  CODE_OUTPUT_NOT_WRITTEN,
  CompileError,
  compilerDiagnostic,
  throwCompiler,
  throwConfig,
  throwIo,
} from "../diagnostics.js";
import type { Diagnostic, SourceLocation } from "../diagnostics.js";
import { SEVERITY_ERROR, SEVERITY_WARNING, ValidationError } from "../diagnostics.js";
import { checkedOptions } from "./config.js";
import type { CompileOptions, CompileSettings } from "./config.js";
import {
  COMPILER_NAME,
  SUPPORTED_TYPST_RANGE,
  VERSION_TIMEOUT_MS,
  findCompiler,
  parseVersion,
  versionIsSupported,
} from "./discovery.js";
import { runProcess } from "./process.js";
import type { ProcessResult } from "./process.js";
import type { CompileResult } from "./result.js";
import {
  createWorkspace,
  removeWorkspace,
  writeSource,
} from "./workspace.js";
import type { Workspace } from "./workspace.js";

// The pattern of a short diagnostic of the Typst compiler. The file of the
// diagnostic may hold a colon, because a path of Windows holds a drive
// letter, so the pattern takes the last pair of numbers of the line.
const SHORT_DIAGNOSTIC =
  /^(?<file>.+):(?<line>\d+):(?<column>\d+):\s+(?<severity>error|warning):\s+(?<message>.*)$/;

// The header of every PDF file.
const PDF_HEADER = [0x25, 0x50, 0x44, 0x46, 0x2d];

/**
 * Compiles a document and returns the PDF.
 *
 * The function validates the document again before it compiles it, it
 * resolves the assets that the document names, it compiles the emitted source
 * in a temporary workspace, and it removes the workspace before it returns.
 * When the options name an output path, the PDF is written to that path
 * atomically, and the result holds no bytes. Otherwise the result holds the
 * bytes of the PDF.
 */
export async function compilePdf(
  document: Document,
  options?: CompileOptions,
): Promise<CompileResult> {
  requireApiInstance(document, Document, "/document", "Document");
  const settings = checkedOptions(options);
  const source = emitSourceOfDocument(document);
  const executable = findCompiler(settings.typstPath);
  const { version, warnings } = await checkVersion(executable, settings);
  const workspace = createWorkspace();
  try {
    await stageAssetsOfDocument(document, settings, workspace);
    writeSource(workspace, source);
    const started = Date.now();
    const result = await runProcess(
      executable,
      compileArguments(workspace),
      workspace.root,
      settings.timeoutMs,
    );
    const durationMs = Date.now() - started;
    const diagnostics = parseDiagnostics(
      result.stderr,
      result.exitCode,
      workspace,
    );
    raiseFailure(result, diagnostics, settings.timeoutMs);
    const content = readOutput(workspace);
    const compilerWarnings = diagnostics.filter(
      (diagnostic) => diagnostic.severity === SEVERITY_WARNING,
    );
    if (settings.outputPath === null) {
      return Object.freeze({
        pdf: content,
        path: null,
        diagnostics: Object.freeze([...warnings, ...compilerWarnings]),
        compilerVersion: version,
        durationMs,
      });
    }
    writeOutput(settings.outputPath, content);
    return Object.freeze({
      pdf: null,
      path: settings.outputPath,
      diagnostics: Object.freeze([...warnings, ...compilerWarnings]),
      compilerVersion: version,
      durationMs,
    });
  } finally {
    removeWorkspace(workspace);
  }
}

/**
 * Compiles a document and writes the PDF to a path.
 *
 * The function writes the PDF atomically, and it leaves no partial file at
 * the path when the compilation fails.
 */
export async function writePdf(
  document: Document,
  outputPath: string,
  options?: CompileOptions,
): Promise<CompileResult> {
  const target = requireApiString(outputPath, "/output_path");
  return compilePdf(document, { ...options, outputPath: target });
}

/**
 * Returns the Typst source of a validated document.
 *
 * The function runs the semantic validation engine and throws a validation
 * error when the engine reports an error, so that the adapter never compiles
 * a document that breaks a rule.
 */
function emitSourceOfDocument(document: Document): string {
  const diagnostics = document.validate();
  const errors = diagnostics.filter(
    (diagnostic) => diagnostic.severity === SEVERITY_ERROR,
  );
  const [first, ...rest] = errors;
  if (first !== undefined) {
    const all: readonly Diagnostic[] = [first, ...rest];
    throw new ValidationError(first.message, all);
  }
  return emitSource(document);
}

/**
 * Copies the assets that the document names into the workspace.
 *
 * A document that names no image and no module needs no asset root, and the
 * adapter compiles it without one.
 */
async function stageAssetsOfDocument(
  document: Document,
  settings: CompileSettings,
  workspace: Workspace,
): Promise<void> {
  if (!hasAssets(document)) {
    return;
  }
  if (settings.assetRoot === null) {
    throwConfig(
      CODE_INVALID_ASSET_ROOT,
      "'/asset_root' is required when the document names an image or a module.",
      "/asset_root",
      { reason: "missing" },
    );
  }
  const plan = resolveAssets(document, { assetRoot: settings.assetRoot });
  stageAssets(plan, workspace.root);
}

/** Returns whether a document names an image or a module. */
function hasAssets(document: Document): boolean {
  if (document.modules.length > 0) {
    return true;
  }
  return document.contents.some((block) => block instanceof Image);
}

/**
 * Returns the arguments of the compilation.
 *
 * The arguments are passed as an array, so that the adapter never invokes a
 * shell. The root of the compilation is the workspace, so that the compiler
 * cannot read a file outside of it, and the cache of the packages is the
 * cache of the workspace, so that every package artifact is removed with the
 * workspace.
 */
function compileArguments(workspace: Workspace): string[] {
  return [
    "compile",
    "--root",
    workspace.root,
    "--format",
    "pdf",
    "--diagnostic-format",
    "short",
    "--package-cache-path",
    workspace.packageCache,
    workspace.document,
    workspace.output,
  ];
}

/**
 * Returns the version of the compiler and the warnings of the check.
 *
 * The function throws a compiler error when the compiler reports no version,
 * when the version is outside the supported range, and when the query fails.
 */
async function checkVersion(
  executable: string,
  settings: CompileSettings,
): Promise<{ readonly version: string; readonly warnings: readonly Diagnostic[] }> {
  const result = await runProcess(
    executable,
    ["--version"],
    process.cwd(),
    VERSION_TIMEOUT_MS,
  );
  if (result.timedOut) {
    throwCompiler(
      CODE_COMPILER_TIMEOUT,
      `'${COMPILER_NAME} --version' timed out after ${VERSION_TIMEOUT_MS / 1000} seconds.`,
      null,
      { timeout_ms: VERSION_TIMEOUT_MS },
    );
  }
  if (result.error !== null) {
    throwCompiler(
      CODE_COMPILER_NOT_FOUND,
      `'${executable}' could not be started.`,
      null,
      { path: executable },
    );
  }
  if (result.exitCode !== 0) {
    throwCompiler(
      CODE_COMPILER_FAILED,
      `'${COMPILER_NAME} --version' exited with the status ${result.exitCode}.`,
      null,
      { raw: result.stderr, exit_code: result.exitCode },
    );
  }
  const version = parseVersion(result.stdout) ?? parseVersion(result.stderr);
  if (version === null) {
    throwCompiler(
      CODE_COMPILER_BAD_VERSION,
      `'${COMPILER_NAME} --version' printed output that holds no version.`,
      null,
      { raw: result.stdout },
    );
  }
  if (versionIsSupported(version)) {
    return { version, warnings: [] };
  }
  const details = { version, supported: SUPPORTED_TYPST_RANGE };
  if (settings.allowUnsupportedTypst) {
    const warning = compilerDiagnostic(
      CODE_COMPILER_UNSUPPORTED,
      `'${COMPILER_NAME} ${version}' is outside the supported range '${SUPPORTED_TYPST_RANGE}'.`,
      null,
      details,
      SEVERITY_WARNING,
    );
    return { version, warnings: [warning] };
  }
  throwCompiler(
    CODE_COMPILER_UNSUPPORTED,
    `'${COMPILER_NAME} ${version}' is outside the supported range '${SUPPORTED_TYPST_RANGE}'.`,
    null,
    details,
  );
}

/**
 * Returns the diagnostics of the short output of the compiler.
 *
 * The function parses every line that holds a short diagnostic. A line that
 * the parser does not understand is left out, and the raw output of the
 * compiler is kept in the details of the diagnostic of the failure.
 */
function parseDiagnostics(
  stderr: string,
  exitCode: number | null,
  workspace: Workspace,
): readonly Diagnostic[] {
  const diagnostics: Diagnostic[] = [];
  for (const line of stderr.split(/\r?\n/)) {
    const match = SHORT_DIAGNOSTIC.exec(line.trim());
    if (match === null || match.groups === undefined) {
      continue;
    }
    const groups = match.groups;
    const severity = groups["severity"] === "error" ? SEVERITY_ERROR : SEVERITY_WARNING;
    const location: SourceLocation = {
      file: displayPath(groups["file"] ?? "", workspace),
      line: Number.parseInt(groups["line"] ?? "0", 10),
      column: Number.parseInt(groups["column"] ?? "0", 10),
    };
    diagnostics.push(
      compilerDiagnostic(
        CODE_COMPILER_FAILED,
        groups["message"] ?? "",
        null,
        { raw: line, exit_code: exitCode },
        severity,
        location,
      ),
    );
  }
  return Object.freeze(diagnostics);
}

/**
 * Throws the error of a compilation that failed.
 *
 * The function throws nothing when the compilation succeeded. A process that
 * ran out of time is a failure of its own, and a process that could not be
 * started is a missing compiler.
 */
function raiseFailure(
  result: ProcessResult,
  diagnostics: readonly Diagnostic[],
  timeoutMs: number,
): void {
  if (result.timedOut) {
    throwCompiler(
      CODE_COMPILER_TIMEOUT,
      `'${COMPILER_NAME} compile' timed out after ${timeoutMs / 1000} seconds.`,
      null,
      { timeout_ms: timeoutMs },
    );
  }
  if (result.error !== null) {
    throwCompiler(
      CODE_COMPILER_NOT_FOUND,
      "the compiler could not be started.",
      null,
      { reason: result.error },
    );
  }
  if (result.exitCode === 0) {
    return;
  }
  const errors = diagnostics.filter(
    (diagnostic) => diagnostic.severity === SEVERITY_ERROR,
  );
  const warnings = diagnostics.filter(
    (diagnostic) => diagnostic.severity === SEVERITY_WARNING,
  );
  const ordered =
    errors.length > 0
      ? errors
      : [
          compilerDiagnostic(
            CODE_COMPILER_FAILED,
            `'${COMPILER_NAME} compile' exited with the status ${result.exitCode}.`,
            null,
            { raw: result.stderr, exit_code: result.exitCode },
          ),
        ];
  const all = Object.freeze([...ordered, ...warnings]);
  const [first] = all;
  if (first === undefined) {
    return;
  }
  throw new CompileError(first.message, all);
}

/**
 * Returns the PDF of the compilation.
 *
 * The output must exist, it must not be empty, and it must start with the
 * header of a PDF file.
 */
function readOutput(workspace: Workspace): Uint8Array {
  let content: Uint8Array;
  try {
    content = fs.readFileSync(workspace.output);
  } catch {
    throwCompiler(
      CODE_COMPILER_INVALID_OUTPUT,
      `'${COMPILER_NAME} compile' produced no output file.`,
      null,
      { path: path.basename(workspace.output) },
    );
  }
  if (content.length === 0) {
    throwCompiler(
      CODE_COMPILER_INVALID_OUTPUT,
      `'${COMPILER_NAME} compile' produced an empty output file.`,
      null,
      { path: path.basename(workspace.output) },
    );
  }
  if (!hasPdfHeader(content)) {
    throwCompiler(
      CODE_COMPILER_INVALID_OUTPUT,
      `'${COMPILER_NAME} compile' produced an output file that is not a PDF.`,
      null,
      { path: path.basename(workspace.output) },
    );
  }
  return content;
}

/** Returns whether a file starts with the header of a PDF file. */
function hasPdfHeader(content: Uint8Array): boolean {
  if (content.length < PDF_HEADER.length) {
    return false;
  }
  return PDF_HEADER.every((byte, index) => content[index] === byte);
}

/**
 * Writes the PDF to its path atomically.
 *
 * The function writes a temporary file in the directory of the output and
 * renames it into place, so that a failure never leaves a partial PDF at the
 * requested path.
 */
function writeOutput(target: string, content: Uint8Array): void {
  const resolved = path.resolve(target);
  const parent = path.dirname(resolved);
  const temporary = path.join(
    parent,
    `.${path.basename(resolved)}.${process.pid}.tmp`,
  );
  try {
    fs.mkdirSync(parent, { recursive: true });
    fs.writeFileSync(temporary, content);
    fs.renameSync(temporary, resolved);
  } catch (error) {
    try {
      fs.rmSync(temporary, { force: true });
    } catch {
      // A temporary file that cannot be removed is left to the host.
    }
    throwIo(
      CODE_OUTPUT_NOT_WRITTEN,
      `'${target}' could not be written: ${reason(error)}.`,
      null,
      { path: target },
    );
  }
}

/**
 * Returns the path of a diagnostic of the compiler.
 *
 * The function removes the prefix of an extended path of Windows and it
 * makes the path relative to the workspace when the path is inside the
 * workspace.
 */
function displayPath(value: string, workspace: Workspace): string {
  let text = value;
  if (text.startsWith("\\\\?\\UNC\\")) {
    text = "\\\\" + text.slice(8);
  } else if (text.startsWith("\\\\?\\")) {
    text = text.slice(4);
  }
  const root = workspace.root;
  if (
    text.toLowerCase().startsWith(root.toLowerCase() + path.sep) &&
    text.length > root.length + 1
  ) {
    return text.slice(root.length + 1);
  }
  return text;
}

/**
 * Returns the reason of a failure of the file system.
 *
 * The message of the error of the host holds the text of the platform, so
 * the adapter reports the name of the error instead, and both SDKs report the
 * same reason for the same failure.
 */
function reason(error: unknown): string {
  const code = errorCode(error);
  const reasons: Readonly<Record<string, string>> = {
    ENOENT: "the file does not exist",
    EACCES: "the file cannot be written",
    EPERM: "the file cannot be written",
    EEXIST: "the file already exists",
    ENOTDIR: "a segment of the path is not a directory",
    EISDIR: "the path is a directory",
    ENAMETOOLONG: "the path is too long",
    ENOSPC: "the device is full",
    EROFS: "the device is read only",
  };
  return reasons[code] ?? "the file system refused the operation";
}

/** Returns the code of a failure of the file system. */
function errorCode(error: unknown): string {
  if (typeof error === "object" && error !== null && "code" in error) {
    const code = (error as { readonly code?: unknown }).code;
    if (typeof code === "string") {
      return code;
    }
  }
  return "";
}
