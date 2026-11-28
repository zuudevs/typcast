/**
 * The configuration of the asset layer.
 *
 * The configuration names the directory that holds the assets of a document.
 * The root is explicit, because the SDK never infers it from the working
 * directory and never reads it from the document. The Python SDK applies the
 * same rule in `src/typcast/assets/config.py`.
 */

/**
 * The configuration of the asset layer.
 *
 * The `assetRoot` is the directory that holds the images and the modules of
 * a document. The path may be relative to the working directory, and the
 * asset layer resolves it to an absolute real path before it uses it.
 */
export interface AssetOptions {
  /** The directory that holds the images and the modules of a document. */
  readonly assetRoot: string;
}
