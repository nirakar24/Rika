#!/usr/bin/env node
// Claude Code hook: when Claude runs a build/test/run command, tell Rika whether it passed.
// Registered for PostToolUse (command succeeded) and PostToolUseFailure (non-zero exit) on Bash/PowerShell.
// Never blocks or fails Claude Code: every path exits 0, errors are swallowed.
// Debug: set RIKA_HOOK_LOG=<file> to append each payload + decision.
"use strict";

// Claude runs lots of small helper commands that aren't "your code running": inline snippets
// (node -e / python -c), board flashing (mpremote), and Rika's own CLI. Don't react to those.
const HELPER = /(^|[\s;&|(])(node|python3?|py)\s+(-I\s+)?-[ce]\s|mpremote|vscode-rika[\\/](cli|claude-hook)\.js/i;

let raw = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (c) => (raw += c));
process.stdin.on("end", async () => {
  try {
    const p = JSON.parse(raw || "{}");
    const cmd = (p.tool_input && p.tool_input.command) || "";
    const res = p.tool_response || {};
    const code = [res.exitCode, res.exit_code, res.returnCode, res.code].find((v) => typeof v === "number");
    const failed = p.hook_event_name === "PostToolUseFailure" || (code !== undefined && code !== 0);
    const interrupted = res.interrupted === true || p.is_interrupt === true;
    const { isBuild } = require("./commands");
    const relevant = !interrupted && isBuild(cmd) && !HELPER.test(cmd);
    if (process.env.RIKA_HOOK_LOG) {
      require("fs").appendFileSync(process.env.RIKA_HOOK_LOG,
        JSON.stringify({ at: new Date().toISOString(), event: p.hook_event_name, cmd, code, failed, relevant, keys: Object.keys(res) }) + "\n");
    }
    if (relevant) {
      const link = require("./link");
      await link.deliver(link.timeLine());                           // keep her clock right even without VS Code
      await link.deliver(failed ? "E fail claude" : "E pass claude"); // "claude": Rika reacts silently
    }
  } catch {
    // Rika unplugged, port busy, odd payload: never Claude Code's problem
  }
  process.exit(0);
});
