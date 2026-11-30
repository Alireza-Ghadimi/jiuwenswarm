import { execFile } from "node:child_process";
import { dirname, join } from "node:path";

export interface HindsightTurn {
  bank: string;
  session: string;
  text: string;
  answer: string;
  turn: string;
}

type Request =
  | ({ action: "retain" } & HindsightTurn)
  | { action: "recall" | "reflect"; bank: string; session: string; text: string };

export function callHindsight(request: Request): Promise<string> {
  const runtime = process.env.MEMT_RUNTIME_DIR;
  const launcher = process.env.JIUWENSWARM_START_CMD;
  const python = process.env.JIUWENSWARM_HINDSIGHT_PYTHON ??
    (launcher ? join(dirname(launcher), "python") : runtime && join(runtime, "swarm-venv", "bin", "python"));
  if (!python) throw new Error("Start the TUI with the GB10 launcher.");
  return new Promise((resolve, reject) => {
    const child = execFile(python, ["-m", "jiuwenswarm.channels.tui.hindsight_bridge"], { timeout: 180000 },
      (error, stdout, stderr) => {
        if (error) return reject(new Error(stderr.trim().slice(-500) || error.message));
        try {
          const reply = JSON.parse(stdout);
          if (typeof reply.error === "string") throw new Error(reply.error);
          if (typeof reply.result !== "string") throw new Error("Invalid Hindsight response.");
          resolve(reply.result);
        } catch (err) { reject(err); }
      });
    child.stdin?.on("error", reject);
    child.stdin?.end(JSON.stringify(request));
  });
}
