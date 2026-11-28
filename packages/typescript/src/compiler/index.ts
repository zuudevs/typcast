/**
 * The compiler adapter of the document IR.
 *
 * The module holds the adapter of the TypeScript SDK. The Python SDK applies
 * the same rules in `src/typcast/compiler/adapter.py`, so that both SDKs
 * compile the same document the same way.
 */

export { DEFAULT_TIMEOUT_MS } from "./config.js";
export type { CompileOptions, CompileSettings } from "./config.js";
export { compilePdf, writePdf } from "./adapter.js";
export {
  COMPILER_NAME,
  MAXIMUM_TYPST_VERSION,
  MINIMUM_TYPST_VERSION,
  SUPPORTED_TYPST_RANGE,
  VERSION_TIMEOUT_MS,
} from "./discovery.js";
export type { CompileResult } from "./result.js";
