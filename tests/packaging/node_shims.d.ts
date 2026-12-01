/**
 * Minimal declarations of the Node.js APIs that the install test uses.
 *
 * The repository pins the TypeScript compiler but not the Node.js type
 * definitions, and the install test needs no other Node.js API. The
 * declarations keep the test type-checked without a toolchain change.
 */

declare module "node:child_process" {
  export function execFileSync(
    command: string,
    args?: readonly string[],
    options?: {
      readonly cwd?: string;
      readonly encoding?: string;
      readonly env?: Record<string, string | undefined>;
      readonly shell?: boolean;
    },
  ): string;
}

declare module "node:fs" {
  export function copyFileSync(source: string, destination: string): void;
  export function existsSync(path: string): boolean;
  export function mkdtempSync(prefix: string): string;
  export function readFileSync(path: string, encoding: "utf-8"): string;
  export function readdirSync(path: string): string[];
  export function writeFileSync(path: string, data: string): void;
}

declare module "node:os" {
  export function tmpdir(): string;
}

declare module "node:path" {
  export function dirname(path: string): string;
  export function join(...parts: string[]): string;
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
