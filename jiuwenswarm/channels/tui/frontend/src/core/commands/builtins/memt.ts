import { addError } from "../helpers.js";
import { CommandKind, type SlashCommand } from "../types.js";

export function createMemTCommand(): SlashCommand {
  return {
    name: "memt",
    description: "Inspect or switch native MemT conversation memory",
    usage: "/memt [status|on|off]",
    takesArgs: true,
    kind: CommandKind.BUILT_IN,
    action: async (ctx, args) => {
      const action = args.trim() || "status";
      if (action !== "status" && action !== "on" && action !== "off") {
        ctx.addItem(addError(ctx.sessionId, "Usage: /memt [status|on|off]"));
        return;
      }
      await ctx.configureMemT(action);
    },
  };
}
