/**
 * The path rules of the asset layer.
 *
 * The rules are the ones of `docs/specifications/assets.md`. They are pure
 * functions of a path string, so that the same path is accepted or rejected
 * the same way on every platform. The Python SDK applies the same rules in
 * `src/typcast/assets/paths.py`.
 */

import {
  CODE_ASSET_TRAVERSAL,
  CODE_ASSET_UNREADABLE,
  CODE_ASSET_UNSAFE_PATH,
  safeValue,
  throwIo,
} from "../diagnostics.js";

/** The maximum number of characters of an asset path. */
export const MAX_ASSET_PATH_LENGTH = 1024;

// The pattern of a drive letter of Windows. A path that starts with one names
// a file of the host, not a file of the asset root.
const DRIVE_PATTERN = /^[A-Za-z]:/;

// The pattern of a URI scheme. A path that starts with one names a remote
// resource, and the MVP supports no remote asset.
const SCHEME_PATTERN = /^[A-Za-z][A-Za-z0-9+.-]*:/;

/**
 * Returns the path of an asset in the normalized form of the layer.
 *
 * The function replaces the separator of Windows with the separator of the
 * document IR, so that the same document names the same asset on every
 * platform, and it checks the rules of the path. A path that breaks a rule
 * throws an asset error that names the node of the document.
 *
 * The `path` is the JSON Pointer of the node that holds the value, such as
 * `/contents/0/path`.
 */
export function normalizeAssetPath(value: string, path: string): string {
  // The length is counted in Unicode code points, so that the same path is
  // accepted or rejected the same way in both SDKs.
  const length = [...value].length;
  if (length > MAX_ASSET_PATH_LENGTH) {
    throwIo(
      CODE_ASSET_UNREADABLE,
      `'${path}' must not hold more than ${MAX_ASSET_PATH_LENGTH} characters, got ${length}.`,
      path,
      { limit: MAX_ASSET_PATH_LENGTH, length },
    );
  }
  for (const character of value) {
    const code = character.codePointAt(0) ?? 0;
    if (code < 0x20 || code === 0x7f) {
      throwIo(
        CODE_ASSET_UNSAFE_PATH,
        `'${path}' must not hold a control character.`,
        path,
        { reason: "control", value: safeValue(value) },
      );
    }
  }
  const normalized = value.replace(/\\/g, "/");
  if (DRIVE_PATTERN.test(normalized) || normalized.startsWith("/")) {
    throwUnsafe(path, value, "absolute");
  }
  if (SCHEME_PATTERN.test(normalized)) {
    throwUnsafe(path, value, "uri");
  }
  for (const segment of normalized.split("/")) {
    if (segment === "") {
      throwUnsafe(path, value, "empty_segment");
    }
    if (segment === ".") {
      throwUnsafe(path, value, "dot_segment");
    }
    if (segment === "..") {
      throwIo(
        CODE_ASSET_TRAVERSAL,
        `'${path}' must not hold a '..' segment.`,
        path,
        { reason: "traversal", value: safeValue(value) },
      );
    }
  }
  return normalized;
}

/** Throws the diagnostic of a path that is not a safe relative path. */
function throwUnsafe(path: string, value: string, reason: string): never {
  const rules: Readonly<Record<string, string>> = {
    absolute: "must be a relative path, got an absolute path",
    uri: "must be a relative path, got a URI",
    empty_segment: "must not hold an empty segment",
    dot_segment: "must not hold a '.' segment",
  };
  throwIo(
    CODE_ASSET_UNSAFE_PATH,
    `'${path}' ${rules[reason]}.`,
    path,
    { reason, value: safeValue(value) },
  );
}
