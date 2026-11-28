/**
 * Minimal declarations of the Node.js APIs that the unit tests use.
 *
 * The repository pins the TypeScript compiler but not the Node.js type
 * definitions, and the tests need no other Node.js API. The declarations
 * keep the tests type-checked without a toolchain change.
 */

declare module "node:fs" {
  export function existsSync(path: string): boolean;
  export function readFileSync(path: string): Uint8Array;
  export function readFileSync(path: string, encoding: "utf-8"): string;
  export function writeFileSync(path: string, data: Uint8Array | string): void;
  export function readdirSync(path: string): string[];
  export function readdirSync(
    path: string,
    options: { readonly withFileTypes: boolean },
  ): readonly {
    readonly name: string;
    isDirectory(): boolean;
    isFile(): boolean;
  }[];
  export function mkdirSync(
    path: string,
    options: { readonly recursive: boolean },
  ): void;
  export function mkdtempSync(prefix: string): string;
  export function rmSync(
    path: string,
    options: { readonly recursive: boolean; readonly force: boolean },
  ): void;
  export function symlinkSync(target: string, path: string): void;
  export function statSync(path: string): { readonly size: number };
  export function realpathSync(path: string): string;
}

declare module "node:os" {
  export function tmpdir(): string;
}

declare module "node:path" {
  export function join(...parts: string[]): string;
  export function dirname(path: string): string;
  export const sep: string;
}

declare module "node:url" {
  export function fileURLToPath(url: string | URL): string;
}

declare const process: {
  cwd(): string;
  exit(code?: number): never;
  readonly platform: string;
  readonly env: Record<string, string | undefined>;
};
