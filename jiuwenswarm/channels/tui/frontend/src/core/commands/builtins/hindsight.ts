import { addError } from "../helpers.js";
import { CommandKind, type SlashCommand } from "../types.js";

export function createHindsightCommand(): SlashCommand {
  const usage = "/hindsight status | mirror <bank> | use <bank> | recall <query> | reflect <query> | retry | off";
  return {
    name: "hindsight", description: "Mirror MemT turns or query a Hindsight memory bank", usage,
    example: "/hindsight mirror user-2", takesArgs: true, kind: CommandKind.BUILT_IN,
    action: async (ctx, args) => {
      const [, action, value] = /^(\S+)(?:\s+([\s\S]+))?$/.exec(args.trim() || "status") ?? [];
      if (((action === "use" || action === "mirror") && /^[a-zA-Z0-9_.-]{1,100}$/.test(value ?? "")) ||
          ((action === "recall" || action === "reflect") && value) ||
          ((action === "off" || action === "status" || action === "retry") && !value)) {
        await ctx.configureHindsight(action, value);
      } else {
        ctx.addItem(addError(ctx.sessionId, usage));
      }
    },
  };
}
