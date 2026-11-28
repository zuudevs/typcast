/**
 * The invocation of the compiler.
 *
 * The adapter invokes the compiler without a shell, passes the arguments as
 * an array, sets the working directory of the process, and captures the
 * standard output and the standard error separately. The Python SDK applies
 * the same rules in `src/typcast/compiler/process.py`.
 */

import { spawn } from "node:child_process";

/** The result of one invocation of the compiler. */
export interface ProcessResult {
  /** The exit code of the process, or `null` when it was killed. */
  readonly exitCode: number | null;
  /** The standard output of the process. */
  readonly stdout: string;
  /** The standard error of the process. */
  readonly stderr: string;
  /** Whether the process was killed because it ran out of time. */
  readonly timedOut: boolean;
  /** The reason of a failure to start the process, or `null`. */
  readonly error: string | null;
}

/**
 * Runs the compiler and returns its result.
 *
 * The function never waits for the process longer than the timeout. A
 * process that runs out of time is killed, and the function returns without
 * waiting for the output of the process, because a child of the compiler
 * can hold the output open after the compiler itself is gone. The output
 * holds the line endings of LF, so that both SDKs report the same text of
 * the compiler.
 */
export function runProcess(
  executable: string,
  args: readonly string[],
  cwd: string,
  timeoutMs: number,
): Promise<ProcessResult> {
  return new Promise<ProcessResult>((resolve) => {
    const child = spawn(executable, [...args], {
      cwd,
      shell: false,
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    let settled = false;
    const decoder = new TextDecoder("utf-8");
    const finish = (result: ProcessResult): void => {
      if (settled) {
        return;
      }
      settled = true;
      clearTimeout(timer);
      resolve(result);
    };
    const timer = setTimeout(() => {
      child.kill();
      child.stdout?.destroy();
      child.stderr?.destroy();
      finish({
        exitCode: null,
        stdout: normalize(stdout),
        stderr: normalize(stderr),
        timedOut: true,
        error: null,
      });
    }, timeoutMs);
    child.stdout?.on("data", (chunk: Uint8Array) => {
      stdout += decoder.decode(chunk, { stream: true });
    });
    child.stderr?.on("data", (chunk: Uint8Array) => {
      stderr += decoder.decode(chunk, { stream: true });
    });
    child.on("error", () => {
      finish({
        exitCode: null,
        stdout: normalize(stdout),
        stderr: normalize(stderr),
        timedOut: false,
        error: "the process could not be started",
      });
    });
    child.on("close", (code: number | null) => {
      finish({
        exitCode: code,
        stdout: normalize(stdout + decoder.decode()),
        stderr: normalize(stderr + decoder.decode()),
        timedOut: false,
        error: null,
      });
    });
  });
}

/** Returns the output of a process with the line endings of LF. */
function normalize(value: string): string {
  return value.replace(/\r\n/g, "\n");
}
