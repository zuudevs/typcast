/**
 * The configuration of the compiler adapter.
 *
 * The configuration names the compiler, the asset root, the timeout of the
 * compilation, and the flag that allows an unsupported Typst version. Every
 * value is passed per call and is never stored in the document. The Python
 * SDK applies the same rules in `src/typcast/compiler/config.py`.
 */

import { requireApiNumber, requireApiOptions, requireApiString } from "../api.js";
import {
  CODE_INVALID_ARGUMENT,
  CODE_INVALID_TIMEOUT,
  safeText,
  safeValue,
  throwApi,
  throwConfig,
} from "../diagnostics.js";

/** The default timeout of one compilation, in milliseconds. */
export const DEFAULT_TIMEOUT_MS = 60_000;

/**
 * The options of one compilation.
 *
 * The `typstPath` names the compiler. The path is empty when the adapter
 * looks for the compiler on the `PATH` of the process. The `assetRoot` is
 * the directory that holds the images and the modules of the document, and
 * it is required only when the document names an image or a module.
 */
export interface CompileOptions {
  /** The path of the Typst compiler. */
  readonly typstPath?: string;
  /** The directory that holds the images and the modules of the document. */
  readonly assetRoot?: string;
  /** The path of the PDF of the compilation. */
  readonly outputPath?: string;
  /** The timeout of the compilation, in milliseconds. */
  readonly timeoutMs?: number;
  /** Whether a Typst version outside the supported range is allowed. */
  readonly allowUnsupportedTypst?: boolean;
}

/** The checked options of one compilation. */
export interface CompileSettings {
  /** The path of the Typst compiler, or `null`. */
  readonly typstPath: string | null;
  /** The directory of the assets, or `null`. */
  readonly assetRoot: string | null;
  /** The path of the PDF, or `null`. */
  readonly outputPath: string | null;
  /** The timeout of the compilation, in milliseconds. */
  readonly timeoutMs: number;
  /** Whether a Typst version outside the supported range is allowed. */
  readonly allowUnsupportedTypst: boolean;
}

/**
 * Returns the checked options of one compilation.
 *
 * The function checks the type of every field of the options, and it checks
 * the value of the timeout. The Python SDK applies the same rules, so that
 * both SDKs reject the same value with the same diagnostic.
 */
export function checkedOptions(options: CompileOptions | undefined): CompileSettings {
  if (options === undefined) {
    return {
      typstPath: null,
      assetRoot: null,
      outputPath: null,
      timeoutMs: DEFAULT_TIMEOUT_MS,
      allowUnsupportedTypst: false,
    };
  }
  const values = requireApiOptions<CompileOptions>(options, "/config", "a CompileOptions object");
  return {
    typstPath: checkedPath(values.typstPath, "/typst_path"),
    assetRoot: checkedPath(values.assetRoot, "/asset_root"),
    outputPath: checkedPath(values.outputPath, "/output_path"),
    timeoutMs: checkedTimeout(values.timeoutMs),
    allowUnsupportedTypst: checkedFlag(
      values.allowUnsupportedTypst,
      "/allow_unsupported_typst",
    ),
  };
}

/** Returns a path of the options after checking its type. */
function checkedPath(value: unknown, path: string): string | null {
  if (value === undefined || value === null) {
    return null;
  }
  const text = requireApiString(value, path);
  if (text === "") {
    throwApi(
      CODE_INVALID_ARGUMENT,
      `'${path}' must be a path.`,
      path,
      { expected: "a path", value: safeValue(value) },
    );
  }
  return text;
}

/**
 * Returns the timeout of the compilation after checking its value.
 *
 * The timeout is a number of milliseconds, so it must be a number that is
 * finite and that is positive.
 */
function checkedTimeout(value: unknown): number {
  if (value === undefined || value === null) {
    return DEFAULT_TIMEOUT_MS;
  }
  const number = requireApiNumber(value, "/timeout_ms");
  if (!Number.isFinite(number) || number <= 0) {
    throwConfig(
      CODE_INVALID_TIMEOUT,
      `'/timeout_ms' must be a positive finite number, got '${safeText(value)}'.`,
      "/timeout_ms",
      { value: safeValue(value) },
    );
  }
  return number;
}

/** Returns the flag of the unsupported version after checking its type. */
function checkedFlag(value: unknown, path: string): boolean {
  if (value === undefined || value === null) {
    return false;
  }
  if (typeof value !== "boolean") {
    throwApi(
      CODE_INVALID_ARGUMENT,
      `'${path}' must be a boolean.`,
      path,
      { expected: "a boolean" },
    );
  }
  return value;
}
