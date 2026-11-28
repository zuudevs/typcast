/**
 * Minimal declarations of the Node.js APIs that the contract runner uses.
 *
 * The repository pins the TypeScript compiler but not the Node.js type
 * definitions, and the contract runner needs no other Node.js API. The
 * declarations keep the runner type-checked without a toolchain change.
 */

declare module "node:fs" {
  export function existsSync(path: string): boolean;
  export function readFileSync(path: string, encoding: "utf-8"): string;
  export function readFileSync(path: string): Uint8Array;
  export function readdirSync(path: string): string[];
  export function readdirSync(
    path: string,
    options: { readonly recursive: boolean },
  ): string[];
  export function readdirSync(
    path: string,
    options: { readonly withFileTypes: boolean },
  ): readonly {
    readonly name: string;
    isDirectory(): boolean;
    isFile(): boolean;
  }[];
  export function statSync(path: string): {
    readonly size: number;
    isFile(): boolean;
  };
  export function mkdirSync(
    path: string,
    options: { readonly recursive: boolean },
  ): void;
  export function copyFileSync(source: string, destination: string): void;
  export function writeFileSync(path: string, data: string): void;
  export function mkdtempSync(prefix: string): string;
  export function rmSync(
    path: string,
    options: { readonly recursive: boolean; readonly force: boolean },
  ): void;
}

declare module "node:os" {
  export function tmpdir(): string;
}

declare module "node:path" {
  export function dirname(path: string): string;
  export function basename(path: string): string;
  export function join(...parts: string[]): string;
  export const sep: string;
}

declare module "node:url" {
  export function fileURLToPath(url: string): string;
}

declare const process: {
  readonly env: Record<string, string | undefined>;
  readonly platform: string;
  cwd(): string;
  exit(code?: number): never;
};
