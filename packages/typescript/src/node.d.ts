/**
 * Minimal declarations of the Node.js APIs that the SDK uses.
 *
 * The repository pins the TypeScript compiler but not the Node.js type
 * definitions, and the asset layer needs no other Node.js API. The
 * declarations keep the SDK type-checked without a toolchain change, and the
 * public API of the SDK holds no Node.js type, so a consumer needs no
 * declaration of its own.
 */

declare module "node:fs" {
  interface RealpathSync {
    (path: string): string;
    native(path: string): string;
  }
  export const realpathSync: RealpathSync;
  export function statSync(path: string): {
    readonly size: number;
    isFile(): boolean;
    isDirectory(): boolean;
  };
  export function existsSync(path: string): boolean;
  export function mkdirSync(
    path: string,
    options: { readonly recursive: boolean },
  ): void;
  export function copyFileSync(source: string, destination: string): void;
  export function accessSync(path: string, mode: number): void;
  export const constants: { readonly R_OK: number };
}

declare module "node:path" {
  export function resolve(...parts: string[]): string;
  export function join(...parts: string[]): string;
  export function dirname(path: string): string;
  export function relative(from: string, to: string): string;
  export function isAbsolute(path: string): boolean;
  export const sep: string;
}
