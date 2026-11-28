/**
 * The temporary workspace of one compilation.
 *
 * The adapter creates a unique directory for every compilation. The directory
 * holds the emitted source, the copied assets, the local packages, the package
 * cache, and the output of the compiler. The adapter removes the directory
 * after the compilation, whatever the result of the compilation is. The
 * Python SDK applies the same rules in `src/typcast/compiler/workspace.py`.
 */

import * as fs from "node:fs";
import * as os from "node:os";
import * as path from "node:path";

/** The name of the emitted source in the workspace. */
export const DOCUMENT_NAME = "document.typ";

/** The name of the output of the compiler in the workspace. */
export const OUTPUT_NAME = "output.pdf";

/**
 * The directory of the local packages in the workspace.
 *
 * Typst looks for a local package in this directory, because the root of the
 * workspace is the root of the compilation.
 */
export const PACKAGES_DIRECTORY = "packages";

/**
 * The directory of the package cache in the workspace.
 *
 * The adapter points the cache of the compiler at it, so that every package
 * artifact stays inside the workspace and is removed with it.
 */
export const PACKAGE_CACHE_DIRECTORY = "package-cache";

/** The directory of one compilation. */
export interface Workspace {
  /** The directory of the workspace. */
  readonly root: string;
  /** The path of the emitted source. */
  readonly document: string;
  /** The path of the output of the compiler. */
  readonly output: string;
  /** The directory of the local packages. */
  readonly packages: string;
  /** The directory of the package cache. */
  readonly packageCache: string;
}

/**
 * Creates the workspace of one compilation.
 *
 * The function creates a unique directory in the temporary directory of the
 * host, and it creates the directories of the local packages and of the
 * package cache.
 */
export function createWorkspace(): Workspace {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "typcast-"));
  const packages = path.join(root, PACKAGES_DIRECTORY);
  const packageCache = path.join(root, PACKAGE_CACHE_DIRECTORY);
  fs.mkdirSync(packages);
  fs.mkdirSync(packageCache);
  return {
    root,
    document: path.join(root, DOCUMENT_NAME),
    output: path.join(root, OUTPUT_NAME),
    packages,
    packageCache,
  };
}

/** Removes the workspace of one compilation. */
export function removeWorkspace(workspace: Workspace): void {
  try {
    fs.rmSync(workspace.root, { recursive: true, force: true });
  } catch {
    // A workspace that cannot be removed is left to the host.
  }
}

/**
 * Writes the emitted source into the workspace.
 *
 * The source is UTF-8 without a byte order mark, and it holds the line
 * endings of LF, so that the compiler reads the same bytes on every
 * platform.
 */
export function writeSource(workspace: Workspace, source: string): void {
  fs.writeFileSync(workspace.document, source, "utf8");
}
