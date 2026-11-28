"""The asset layer of the document IR.

The layer resolves the images and the modules of a document against an
explicit asset root, and it copies them into a workspace that mirrors their
relative paths. The TypeScript SDK applies the same rules in
`src/assets/index.ts`.
"""

from __future__ import annotations

from typcast.assets.config import AssetConfig
from typcast.assets.paths import MAX_ASSET_PATH_LENGTH, normalize_asset_path
from typcast.assets.resolver import (
    MAX_IMAGE_BYTES,
    MAX_MODULE_BYTES,
    MAX_TOTAL_ASSET_BYTES,
    AssetPlan,
    ResolvedAsset,
    StagedAsset,
    resolve_assets,
    stage_assets,
)

__all__ = [
    "MAX_ASSET_PATH_LENGTH",
    "MAX_IMAGE_BYTES",
    "MAX_MODULE_BYTES",
    "MAX_TOTAL_ASSET_BYTES",
    "AssetConfig",
    "AssetPlan",
    "ResolvedAsset",
    "StagedAsset",
    "normalize_asset_path",
    "resolve_assets",
    "stage_assets",
]
