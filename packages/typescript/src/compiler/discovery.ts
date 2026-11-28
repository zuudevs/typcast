/**
 * The discovery of the Typst compiler and the rule of its version.
 *
 * The adapter resolves the compiler in the order of the compiler
 * specification: the explicit path of the configuration first, and the
 * `typst` executable of the `PATH` of the process second. The adapter never
 * searches arbitrary directories, never installs the compiler, and never
 * invokes a shell. The Python SDK applies the same rules in
 * `src/typcast/compiler/discovery.py`.
 */

import * as fs from "node:fs";
import * as path from "node:path";

import {
  CODE_COMPILER_NOT_FOUND,
  CODE_INVALID_COMPILER_PATH,
  safeValue,
  throwCompiler,
  throwConfig,
} from "../diagnostics.js";

/** The name of the compiler on the `PATH` of the process. */
export const COMPILER_NAME = "typst";

/** The oldest supported version of the compiler. */
export const MINIMUM_TYPST_VERSION = "0.15.0";

/** The first version that the supported range does not hold. */
export const MAXIMUM_TYPST_VERSION = "0.16.0";

/** The supported range, as it is shown in the messages of the diagnostics. */
export const SUPPORTED_TYPST_RANGE = ">=0.15.0 <0.16.0";

/** The timeout of the version query, in milliseconds. */
export const VERSION_TIMEOUT_MS = 10_000;

// The pattern of a semantic version in the output of the version query.
const VERSION_PATTERN = /(\d+)\.(\d+)\.(\d+)/;

// The extensions that Windows uses to find an executable. The adapter reads
// the `PATHEXT` of the process and falls back to the list of the platform.
const DEFAULT_PATHEXT = ".COM;.EXE;.BAT;.CMD";

/**
 * Returns the compiler that the adapter invokes.
 *
 * The explicit path of the configuration wins over the `PATH` of the
 * process. A path that names no executable file is reported, and the
 * adapter never searches another directory for it.
 */
export function findCompiler(typstPath: string | null): string {
  if (typstPath !== null) {
    return explicitCompiler(typstPath);
  }
  return compilerOnPath();
}

/**
 * Returns the first semantic version of the output of the version query.
 *
 * The function returns `null` when the output holds no version, and the
 * adapter reports the failure with `TYPCAST-COMPILER-0006`.
 */
export function parseVersion(output: string): string | null {
  const match = VERSION_PATTERN.exec(output);
  if (match === null) {
    return null;
  }
  return `${match[1]}.${match[2]}.${match[3]}`;
}

/** Returns whether a version is inside the supported range. */
export function versionIsSupported(version: string): boolean {
  return compareVersions(version, MINIMUM_TYPST_VERSION) >= 0 &&
    compareVersions(version, MAXIMUM_TYPST_VERSION) < 0;
}

/** Compares two versions of the compiler. */
function compareVersions(left: string, right: string): number {
  const first = left.split(".").map((part) => Number.parseInt(part, 10));
  const second = right.split(".").map((part) => Number.parseInt(part, 10));
  for (let index = 0; index < 3; index += 1) {
    const difference = (first[index] ?? 0) - (second[index] ?? 0);
    if (difference !== 0) {
      return difference;
    }
  }
  return 0;
}

/** Returns the compiler of the explicit path of the configuration. */
function explicitCompiler(typstPath: string): string {
  const candidate = path.resolve(typstPath);
  for (const name of candidateNames(candidate)) {
    if (!fs.existsSync(name)) {
      continue;
    }
    let status: { isFile(): boolean };
    try {
      status = fs.statSync(name);
    } catch {
      continue;
    }
    if (!status.isFile()) {
      throwConfig(
        CODE_INVALID_COMPILER_PATH,
        `'/typst_path' names '${typstPath}', which is not an executable file.`,
        "/typst_path",
        { reason: "not_a_file", value: safeValue(typstPath) },
      );
    }
    if (!isExecutable(name)) {
      throwConfig(
        CODE_INVALID_COMPILER_PATH,
        `'/typst_path' names '${typstPath}', which is not an executable file.`,
        "/typst_path",
        { reason: "not_executable", value: safeValue(typstPath) },
      );
    }
    return name;
  }
  throwCompiler(
    CODE_COMPILER_NOT_FOUND,
    `'/typst_path' names '${typstPath}', which does not exist.`,
    null,
    { path: typstPath },
  );
}

/** Returns the compiler of the `PATH` of the process. */
function compilerOnPath(): string {
  const value = process.env["PATH"] ?? "";
  for (const entry of value.split(path.delimiter)) {
    if (entry === "") {
      continue;
    }
    for (const name of candidateNames(path.join(entry, COMPILER_NAME))) {
      let status: { isFile(): boolean };
      try {
        status = fs.statSync(name);
      } catch {
        continue;
      }
      if (status.isFile() && isExecutable(name)) {
        return name;
      }
    }
  }
  throwCompiler(
    CODE_COMPILER_NOT_FOUND,
    `'${COMPILER_NAME}' was not found on the PATH.`,
    null,
    { command: COMPILER_NAME },
  );
}

/**
 * Returns the names that a path of the compiler can have.
 *
 * Windows finds an executable through the extensions of the `PATHEXT` of
 * the process, so a path without an extension names the file of every
 * extension. The other platforms use the path as it is.
 */
function candidateNames(candidate: string): string[] {
  if (process.platform !== "win32" || path.extname(candidate) !== "") {
    return [candidate];
  }
  const names = [candidate];
  for (const extension of pathext()) {
    names.push(candidate + extension);
  }
  return names;
}

/** Returns the extensions that Windows uses to find an executable. */
function pathext(): string[] {
  const value = process.env["PATHEXT"] ?? DEFAULT_PATHEXT;
  return value
    .split(";")
    .map((entry) => entry.trim())
    .filter((entry) => entry !== "");
}

/**
 * Returns whether a file can be executed by the process.
 *
 * Windows decides with the extension of the file, so every file is an
 * executable there. The other platforms use the permission of the file.
 */
function isExecutable(candidate: string): boolean {
  if (process.platform === "win32") {
    return true;
  }
  try {
    fs.accessSync(candidate, fs.constants.X_OK);
    return true;
  } catch {
    return false;
  }
}
