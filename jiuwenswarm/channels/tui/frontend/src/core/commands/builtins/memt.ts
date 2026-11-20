import { addError } from "../helpers.js";
import { CommandKind, type SlashCommand } from "../types.js";

export function createMemTCommand(): SlashCommand {
  const usage = "/memt [status|list|use <name>|on|off]";
  return {
    name: "memt",
    description: "Inspect or switch native MemT conversation memory",
    usage,
    example: "/memt use user-2",
    takesArgs: true,
    kind: CommandKind.BUILT_IN,
    action: async (ctx, args) => {
      const [action, name, extra] = (args.trim() || "status").split(/\s+/);
      if (action === "use" && name && !extra) {
        await ctx.configureMemT("use", name);
      } else if (!name && (action === "status" || action === "list" || action === "on" || action === "off")) {
        await ctx.configureMemT(action);
      } else {
        ctx.addItem(addError(ctx.sessionId, `Usage: ${usage}`));
      }
    },
  };
}
