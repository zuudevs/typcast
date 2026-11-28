/**
 * Minimal declarations of the Node.js APIs that the SDK uses.
 *
 * The repository pins the TypeScript compiler but not the Node.js type
 * definitions, and the asset layer and the compiler adapter need no other
 * Node.js API. The declarations keep the SDK type-checked without a toolchain
 * change, and the public API of the SDK holds no Node.js type, so a consumer
 * needs no declaration of its own.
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
    options?: { readonly recursive?: boolean },
  ): void;
  export function mkdtempSync(prefix: string): string;
  export function copyFileSync(source: string, destination: string): void;
  export function accessSync(path: string, mode: number): void;
  export function readFileSync(path: string): Uint8Array;
  export function writeFileSync(
    path: string,
    content: string | Uint8Array,
    encoding?: string,
  ): void;
  export function renameSync(source: string, destination: string): void;
  export function rmSync(
    path: string,
    options?: { readonly recursive?: boolean; readonly force?: boolean },
  ): void;
  export const constants: { readonly R_OK: number; readonly X_OK: number };
}

declare module "node:path" {
  export function resolve(...parts: string[]): string;
  export function join(...parts: string[]): string;
  export function dirname(path: string): string;
  export function basename(path: string): string;
  export function relative(from: string, to: string): string;
  export function isAbsolute(path: string): boolean;
  export function extname(path: string): string;
  export const sep: string;
  export const delimiter: string;
}

declare module "node:os" {
  export function tmpdir(): string;
}

declare module "node:child_process" {
  export interface ProcessStream {
    on(event: "data", listener: (chunk: Uint8Array) => void): void;
    destroy(): void;
  }
  export interface ChildProcess {
    readonly stdout: ProcessStream | null;
    readonly stderr: ProcessStream | null;
    kill(signal?: string | number): boolean;
    on(event: string, listener: (...args: never[]) => void): this;
  }
  export interface SpawnOptions {
    readonly cwd?: string;
    readonly shell?: boolean;
    readonly windowsHide?: boolean;
    readonly stdio?: ReadonlyArray<"ignore" | "pipe" | "inherit">;
  }
  export function spawn(
    command: string,
    args?: readonly string[],
    options?: SpawnOptions,
  ): ChildProcess;
}

/** The process of the host, as the compiler adapter reads it. */
declare const process: {
  readonly env: Readonly<Record<string, string | undefined>>;
  readonly platform: string;
  readonly pid: number;
  cwd(): string;
};
