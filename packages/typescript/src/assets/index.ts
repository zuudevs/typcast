/**
 * The asset layer of the document IR.
 *
 * The layer resolves the images and the modules of a document against an
 * explicit asset root, and it copies them into a workspace that mirrors their
 * relative paths. The Python SDK applies the same rules in
 * `src/typcast/assets/__init__.py`.
 */

export { MAX_ASSET_PATH_LENGTH, normalizeAssetPath } from "./paths.js";
export type { AssetOptions } from "./config.js";
export {
  MAX_IMAGE_BYTES,
  MAX_MODULE_BYTES,
  MAX_TOTAL_ASSET_BYTES,
  AssetPlan,
  resolveAssets,
  stageAssets,
} from "./resolver.js";
export type { ResolvedAsset, StagedAsset } from "./resolver.js";
