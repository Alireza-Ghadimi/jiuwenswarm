import { execFile, execFileSync } from "node:child_process";

interface MemTStatus {
  path: string;
  exists: boolean;
  memories: string[];
}

interface MemTReply {
  path: string;
  answer: string;
  restored: boolean;
  saved: boolean;
  warning?: string;
}

function localClient(): { python: string; script: string } {
  const python = process.env.MEMT_PYTHON;
  const script = process.env.JIUWENSWARM_TUI_MEMT_HELPER;
  if (!python || !script) throw new Error("Start the TUI with run-memt-gb10-tui.sh.");
  return { python, script };
}

// Metadata reads inspect local filenames only. Finish selecting a memory before
// the next line of pasted terminal input can dispatch a chat to the old one.
export function getMemTStatus(session: string, memory: string | null): MemTStatus {
  const { python, script } = localClient();
  const output = execFileSync(python, [script], {
    input: JSON.stringify({ action: "status", session, memory }),
    encoding: "utf8",
    stdio: "pipe",
    timeout: 5000,
  });
  const result = JSON.parse(output);
  if (typeof result?.path !== "string" || typeof result.exists !== "boolean"
    || !Array.isArray(result.memories) || !result.memories.every((name: unknown) => typeof name === "string")) {
    throw new Error("Invalid memory status from the local MemT client.");
  }
  return result;
}

export function memtChat(session: string, memory: string | null, prompt: string): Promise<MemTReply> {
  const { python, script } = localClient();
  return new Promise((resolve, reject) => {
    const child = execFile(python, [script], { encoding: "utf8" }, (error, stdout, stderr) => {
      if (error) return reject(new Error(stderr.trim() || error.message));
      try {
        const result = JSON.parse(stdout);
        if (typeof result?.path !== "string" || typeof result.answer !== "string" || typeof result.restored !== "boolean"
          || typeof result.saved !== "boolean" || (!result.saved && typeof result.warning !== "string")) {
          throw new Error();
        }
        resolve(result);
      } catch {
        reject(new Error("Invalid response from the local MemT client."));
      }
    });
    child.stdin?.on("error", reject);
    child.stdin?.end(JSON.stringify({ session, memory, action: "chat", prompt }));
  });
}
