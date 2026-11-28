/**
 * Typcast: the TypeScript SDK for generating Typst documents.
 *
 * The package exposes the immutable document model of the IR. The model
 * serializes to the language-neutral document IR and reads it back, and the
 * validation engine checks the semantic rules of a document. The fluent
 * builder is the primary API of the SDK, the emitter turns a document
 * into Typst source, the asset layer resolves the files that a document
 * references, and the compiler adapter turns a document into a PDF.
 */

export {
  CODE_ASSET_NOT_FOUND,
  CODE_ASSET_SPECIAL_FILE,
  CODE_ASSET_TRAVERSAL,
  CODE_ASSET_UNREADABLE,
  CODE_ASSET_UNSAFE_PATH,
  CODE_COMPILER_BAD_VERSION,
  CODE_COMPILER_FAILED,
  CODE_COMPILER_INVALID_OUTPUT,
  CODE_COMPILER_NOT_FOUND,
  CODE_COMPILER_TIMEOUT,
  CODE_COMPILER_UNSUPPORTED,
  CODE_EMPTY_CONTENT,
  CODE_EMIT_INVARIANT,
  CODE_EMIT_UNKNOWN_TYPE,
  CODE_EMIT_UNSAFE_VALUE,
  CODE_INVALID_ARGUMENT,
  CODE_INVALID_ASSET_ROOT,
  CODE_INVALID_COMPILER_PATH,
  CODE_INVALID_DATE,
  CODE_INVALID_ENUM,
  CODE_INVALID_HEADING_LEVEL,
  CODE_INVALID_LENGTH,
  CODE_INVALID_MODULE_ALIAS,
  CODE_INVALID_RAW_LIMIT,
  CODE_INVALID_STATE,
  CODE_INVALID_TIMEOUT,
  CODE_MALFORMED_JSON,
  CODE_MODULE_ALIAS_AND_ITEMS,
  CODE_NOT_SERIALIZABLE,
  CODE_OUTPUT_NOT_WRITTEN,
  CODE_RAW_TOO_LARGE,
  CODE_REQUIRED_FIELD,
  CODE_ROOT_SHAPE,
  CODE_SCHEMA_UNSUPPORTED_KEYWORD,
  CODE_SCHEMA_VIOLATION,
  CODE_STRING_TOO_LONG,
  CODE_TABLE_SHAPE,
  CODE_UNKNOWN_FIELD,
  CODE_UNSUPPORTED_VERSION,
  ApiUsageError,
  AssetError,
  CompileError,
  ConfigError,
  EmitError,
  PHASE_API,
  PHASE_COMPILER,
  PHASE_CONFIG,
  PHASE_EMIT,
  PHASE_IO,
  PHASE_SERIALIZATION,
  PHASE_VALIDATION,
  SEVERITY_ERROR,
  SEVERITY_INFO,
  SEVERITY_WARNING,
  SerializationError,
  TypcastError,
  ValidationError,
} from "./diagnostics.js";
export type { Diagnostic, SourceLocation } from "./diagnostics.js";
export {
  MAX_ASSET_PATH_LENGTH,
  MAX_IMAGE_BYTES,
  MAX_MODULE_BYTES,
  MAX_TOTAL_ASSET_BYTES,
  AssetPlan,
  normalizeAssetPath,
  resolveAssets,
  stageAssets,
} from "./assets/index.js";
export type {
  AssetOptions,
  ResolvedAsset,
  StagedAsset,
} from "./assets/index.js";
export {
  COMPILER_NAME,
  DEFAULT_TIMEOUT_MS,
  MAXIMUM_TYPST_VERSION,
  MINIMUM_TYPST_VERSION,
  SUPPORTED_TYPST_RANGE,
  VERSION_TIMEOUT_MS,
  compilePdf,
  writePdf,
} from "./compiler/index.js";
export type {
  CompileOptions,
  CompileResult,
} from "./compiler/index.js";
export {
  DocumentBuilder,
  bold,
  cell,
  column,
  italic,
  lineBreak,
  link,
  monospace,
  rawInline,
  text,
} from "./builder/index.js";
export type {
  Content,
  ContentGroup,
  ImageOptions,
  ModuleOptions,
  PageOptions,
  TableOptions,
} from "./builder/index.js";
export {
  Bold,
  Document,
  Heading,
  Image,
  Italic,
  Length,
  LineBreak,
  Link,
  ListBlock,
  Margin,
  Metadata,
  Module,
  Monospace,
  Page,
  PageBreak,
  Paragraph,
  RawBlock,
  RawSpan,
  Table,
  TableColumn,
  Text,
} from "./models/index.js";
export type {
  Alignment,
  Block,
  LengthUnit,
  Orientation,
  RawFormat,
  Span,
} from "./models/index.js";
export { validateSchema } from "./schema/index.js";
export {
  DEFAULT_MAX_RAW_BYTES,
  resolveOptions,
  utf8Length,
  validateDocument,
} from "./validations/index.js";
export type {
  ResolvedOptions,
  TypcastOptions,
} from "./validations/index.js";
export { SCHEMA_VERSION, VERSION } from "./version.js";
