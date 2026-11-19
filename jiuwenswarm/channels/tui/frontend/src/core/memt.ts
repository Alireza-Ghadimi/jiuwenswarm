import { execFile } from "node:child_process";

interface MemTStatus {
  path: string;
  exists: boolean;
}

interface MemTReply {
  path: string;
  answer: string;
  restored: boolean;
  saved: boolean;
  warning?: string;
}

export function memtRequest(session: string, action: "status"): Promise<MemTStatus>;
export function memtRequest(session: string, action: "chat", prompt: string): Promise<MemTReply>;
export function memtRequest(session: string, action: "status" | "chat", prompt?: string): Promise<MemTStatus | MemTReply> {
  return new Promise((resolve, reject) => {
    const python = process.env.MEMT_PYTHON;
    const script = process.env.JIUWENSWARM_TUI_MEMT_HELPER;
    if (!python || !script) throw new Error("Start the TUI with run-memt-gb10-tui.sh.");
    const child = execFile(python, [script], { encoding: "utf8" }, (error, stdout, stderr) => {
      if (error) return reject(new Error(stderr.trim() || error.message));
      try {
        const result = JSON.parse(stdout);
        const valid = result && typeof result.path === "string" && (action === "status"
          ? typeof result.exists === "boolean"
          : typeof result.answer === "string" && typeof result.restored === "boolean"
            && typeof result.saved === "boolean" && (result.saved || typeof result.warning === "string"));
        if (!valid) throw new Error();
        resolve(result);
      } catch {
        reject(new Error("Invalid response from the local MemT client."));
      }
    });
    child.stdin?.on("error", reject);
    child.stdin?.end(JSON.stringify({ session, action, prompt }));
  });
}
