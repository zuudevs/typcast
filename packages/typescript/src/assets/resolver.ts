/**
 * The resolution of the assets of a document.
 *
 * The layer finds the files that a document references, checks them against
 * the rules of `docs/specifications/assets.md`, and copies them into a
 * workspace that mirrors their relative paths. The Python SDK applies the
 * same rules in `src/typcast/assets/resolver.py`, so that both SDKs resolve
 * the same document the same way.
 */

import * as fs from "node:fs";
import * as path from "node:path";

import { requireApiInstance, requireApiOptions, requireApiString } from "../api.js";
import {
  CODE_ASSET_NOT_FOUND,
  CODE_ASSET_SPECIAL_FILE,
  CODE_ASSET_TRAVERSAL,
  CODE_ASSET_UNREADABLE,
  CODE_INVALID_ASSET_ROOT,
  CODE_OUTPUT_NOT_WRITTEN,
  safeValue,
  throwConfig,
  throwIo,
} from "../diagnostics.js";
import { Image } from "../models/blocks.js";
import { Document } from "../models/document.js";
import { normalizeAssetPath } from "./paths.js";
import type { AssetOptions } from "./config.js";

/** The maximum number of bytes of one image. */
export const MAX_IMAGE_BYTES = 52_428_800;

/** The maximum number of bytes of one module. */
export const MAX_MODULE_BYTES = 10_485_760;

/** The maximum number of bytes of all the assets of one document. */
export const MAX_TOTAL_ASSET_BYTES = 524_288_000;

/** One file of the asset root that a document references. */
export interface ResolvedAsset {
  /** The normalized relative path of the file, such as `figures/revenue.png`. */
  readonly path: string;
  /** The absolute real path of the file. */
  readonly source: string;
  /** The number of bytes of the file. */
  readonly size: number;
  /** The kind of the reference: `image` or `module`. */
  readonly kind: "image" | "module";
}

/** The files of the asset root that a document references. */
export class AssetPlan {
  /** The absolute real path of the asset root. */
  readonly root: string;
  /** The resolved files, in the order of the document. */
  readonly assets: readonly ResolvedAsset[];

  constructor(root: string, assets: readonly ResolvedAsset[]) {
    this.root = root;
    this.assets = Object.freeze([...assets]);
    Object.freeze(this);
  }
}

/** One file that the layer copied into a workspace. */
export interface StagedAsset {
  /** The normalized relative path of the file. */
  readonly path: string;
  /** The number of bytes of the file. */
  readonly size: number;
}

/** One path that a document names. */
interface Reference {
  /** The path as the document holds it. */
  readonly value: string;
  /** The JSON Pointer of the node that holds the path. */
  readonly path: string;
  /** The kind of the reference: `image` or `module`. */
  readonly kind: "image" | "module";
}

/**
 * Returns the files that a document references.
 *
 * The function resolves every image and every module of the document
 * against the asset root of the options. A path that breaks a rule of
 * `docs/specifications/assets.md` throws an error, and the function returns
 * no partial plan.
 */
export function resolveAssets(
  document: Document,
  options: AssetOptions,
): AssetPlan {
  requireApiInstance(document, Document, "/document", "Document");
  requireApiOptions(options, "/config", "an AssetOptions object");
  const root = resolveRoot(requireApiString(options.assetRoot, "/asset_root"));
  const assets: ResolvedAsset[] = [];
  const sources = new Map<string, string>();
  for (const reference of references(document)) {
    const normalized = normalizeAssetPath(reference.value, reference.path);
    const resolved = resolveFile(root, normalized, reference);
    const previous = sources.get(normalized);
    if (previous !== undefined) {
      if (previous !== resolved.source) {
        throwIo(
          CODE_ASSET_UNREADABLE,
          `'${reference.path}' names the file '${normalized}', which another file of the document already names.`,
          reference.path,
          { path: normalized, reason: "conflict" },
        );
      }
      // A path that two nodes name is copied once.
      continue;
    }
    sources.set(normalized, resolved.source);
    assets.push(resolved);
  }
  return new AssetPlan(root, assets);
}

/**
 * Copies the files of a plan into a workspace.
 *
 * The function mirrors the relative paths of the files in the workspace, so
 * that the emitted source names them the same way. The workspace is created
 * when it does not exist, and the function returns the files that it copied.
 */
export function stageAssets(
  plan: AssetPlan,
  destination: string,
): readonly StagedAsset[] {
  requireApiInstance(plan, AssetPlan, "/plan", "AssetPlan");
  const target = path.resolve(requireApiString(destination, "/destination"));
  makeDirectory(target);
  let total = 0;
  const staged: StagedAsset[] = [];
  const sources = new Map<string, string>();
  for (const asset of plan.assets) {
    const previous = sources.get(asset.path);
    if (previous !== undefined) {
      if (previous !== asset.source) {
        throwIo(
          CODE_ASSET_UNREADABLE,
          `'${asset.path}' is the destination of two different files.`,
          null,
          { path: asset.path, reason: "conflict" },
        );
      }
      // A path that two files of the plan name is copied once.
      continue;
    }
    total += asset.size;
    if (total > MAX_TOTAL_ASSET_BYTES) {
      throwIo(
        CODE_ASSET_UNREADABLE,
        `the assets of the document must not hold more than ${MAX_TOTAL_ASSET_BYTES} bytes, got ${total}.`,
        null,
        { limit: MAX_TOTAL_ASSET_BYTES, bytes: total },
      );
    }
    sources.set(asset.path, asset.source);
    const destinationPath = path.join(target, asset.path);
    makeDirectory(path.dirname(destinationPath));
    try {
      fs.copyFileSync(asset.source, destinationPath);
    } catch (error) {
      throwIo(
        CODE_OUTPUT_NOT_WRITTEN,
        `'${asset.path}' could not be written: ${reason(error)}.`,
        null,
        { path: asset.path },
      );
    }
    staged.push(Object.freeze({ path: asset.path, size: asset.size }));
  }
  return Object.freeze(staged);
}

/**
 * Returns the paths that a document names.
 *
 * The blocks come before the modules, because the IR holds the blocks first.
 * The order is the order of the validation engine, so that both SDKs report
 * the same problem of the same document.
 */
function references(document: Document): readonly Reference[] {
  const found: Reference[] = [];
  document.contents.forEach((block, index) => {
    if (block instanceof Image) {
      found.push({
        value: block.path,
        path: `/contents/${index}/path`,
        kind: "image",
      });
    }
  });
  document.modules.forEach((module, index) => {
    found.push({
      value: module.path,
      path: `/modules/${index}/path`,
      kind: "module",
    });
  });
  return found;
}

/**
 * Returns the absolute real path of the asset root.
 *
 * The root must be an existing directory that the process can read. A root
 * that is missing or that is not a directory is a configuration error, and
 * it is reported before the layer reads a file of it.
 */
function resolveRoot(value: string): string {
  let real: string;
  try {
    real = fs.realpathSync.native(path.resolve(value));
  } catch {
    throwInvalidRoot(value, "missing");
  }
  let status: { isFile(): boolean; isDirectory(): boolean };
  try {
    status = fs.statSync(real);
  } catch {
    throwInvalidRoot(value, "missing");
  }
  if (!status.isDirectory()) {
    throwInvalidRoot(value, "not_a_directory");
  }
  try {
    fs.accessSync(real, fs.constants.R_OK);
  } catch {
    throwInvalidRoot(value, "unreadable");
  }
  return real;
}

/**
 * Returns the file that a path of the document names.
 *
 * The file must exist, it must be a regular file, it must be readable, and
 * its real path must stay inside the asset root.
 */
function resolveFile(
  root: string,
  normalized: string,
  reference: Reference,
): ResolvedAsset {
  const candidate = path.join(root, normalized);
  let real: string;
  try {
    real = fs.realpathSync.native(candidate);
  } catch (error) {
    if (errorCode(error) === "ENOENT") {
      throwIo(
        CODE_ASSET_NOT_FOUND,
        `'${reference.path}' names the file '${normalized}', which does not exist.`,
        reference.path,
        { path: normalized },
      );
    }
    throwIo(
      CODE_ASSET_UNREADABLE,
      `'${reference.path}' names the file '${normalized}', which could not be resolved: ${reason(error)}.`,
      reference.path,
      { path: normalized },
    );
  }
  if (!isInside(root, real)) {
    throwIo(
      CODE_ASSET_TRAVERSAL,
      `'${reference.path}' names the file '${normalized}', which is outside the asset root.`,
      reference.path,
      { path: normalized, reason: "outside_root" },
    );
  }
  let status: { readonly size: number; isFile(): boolean };
  try {
    status = fs.statSync(real);
  } catch (error) {
    throwIo(
      CODE_ASSET_UNREADABLE,
      `'${reference.path}' names the file '${normalized}', which could not be read: ${reason(error)}.`,
      reference.path,
      { path: normalized },
    );
  }
  if (!status.isFile()) {
    throwIo(
      CODE_ASSET_SPECIAL_FILE,
      `'${reference.path}' names the file '${normalized}', which is not a regular file.`,
      reference.path,
      { path: normalized },
    );
  }
  const size = status.size;
  const limit = reference.kind === "image" ? MAX_IMAGE_BYTES : MAX_MODULE_BYTES;
  if (size > limit) {
    throwIo(
      CODE_ASSET_UNREADABLE,
      `'${reference.path}' names the file '${normalized}', which holds more than ${limit} bytes.`,
      reference.path,
      { limit, bytes: size, path: normalized },
    );
  }
  try {
    fs.accessSync(real, fs.constants.R_OK);
  } catch (error) {
    throwIo(
      CODE_ASSET_UNREADABLE,
      `'${reference.path}' names the file '${normalized}', which could not be read: ${reason(error)}.`,
      reference.path,
      { path: normalized },
    );
  }
  return Object.freeze({
    path: normalized,
    source: real,
    size,
    kind: reference.kind,
  });
}

/**
 * Returns whether a real path stays inside the real asset root.
 *
 * The comparison follows the case rules of the host file system, because the
 * SDK does not make the paths of Windows case-sensitive.
 */
function isInside(root: string, candidate: string): boolean {
  const difference = path.relative(root, candidate);
  if (difference === "") {
    return true;
  }
  if (difference.startsWith("..")) {
    return false;
  }
  return !path.isAbsolute(difference);
}

/** Creates a directory of the workspace. */
function makeDirectory(target: string): void {
  try {
    fs.mkdirSync(target, { recursive: true });
  } catch (error) {
    throwIo(
      CODE_OUTPUT_NOT_WRITTEN,
      `'${target}' could not be created: ${reason(error)}.`,
      null,
      { path: target },
    );
  }
}

/** Throws the diagnostic of an asset root that the layer cannot use. */
function throwInvalidRoot(value: string, reason: string): never {
  const rules: Readonly<Record<string, string>> = {
    missing: "does not exist",
    not_a_directory: "is not a directory",
    unreadable: "is not readable",
  };
  throwConfig(
    CODE_INVALID_ASSET_ROOT,
    `'/asset_root' ${rules[reason]}.`,
    "/asset_root",
    { reason, value: safeValue(value) },
  );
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

/**
 * Returns the reason of a failure of the file system.
 *
 * The message of the error of the host holds the text of the platform, so
 * the layer reports the name of the error instead, and both SDKs report the
 * same reason for the same failure.
 */
function reason(error: unknown): string {
  const reasons: Readonly<Record<string, string>> = {
    ENOENT: "the file does not exist",
    EACCES: "the file cannot be read",
    EPERM: "the file cannot be read",
    ELOOP: "the file holds a symbolic link loop",
    ENOTDIR: "a segment of the path is not a directory",
    EISDIR: "the path is a directory",
    ENAMETOOLONG: "the path is too long",
    EXDEV: "the file is on another device",
  };
  return reasons[errorCode(error)] ?? "the file system refused the operation";
}
