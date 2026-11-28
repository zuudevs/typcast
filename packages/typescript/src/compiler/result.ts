/**
 * The result of one compilation.
 *
 * The result holds the PDF of the document, the diagnostics of the compiler,
 * the version of the compiler, and the time that the invocation took. The
 * Python SDK applies the same shape in `src/typcast/compiler/result.py`.
 */

import type { Diagnostic } from "../diagnostics.js";

/** The result of one compilation. */
export interface CompileResult {
  /** The bytes of the PDF, or `null` when the PDF was written to a path. */
  readonly pdf: Uint8Array | null;
  /** The path of the PDF, or `null` when the PDF was returned as bytes. */
  readonly path: string | null;
  /**
   * The warnings of the compilation, including the warning of an unsupported
   * version of the compiler.
   */
  readonly diagnostics: readonly Diagnostic[];
  /** The version that the compiler reported. */
  readonly compilerVersion: string;
  /** The wall-clock time of the invocation of the compiler, in milliseconds. */
  readonly durationMs: number;
}
