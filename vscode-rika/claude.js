// Connect Rika to Claude Code (user level): Rika reacts when Claude runs your builds/tests.
// The hook scripts are copied to ~/.claude/rika/ (a path that survives extension updates, unlike the
// versioned extension folder) and a hook entry is MERGED into ~/.claude/settings.json.
// Our entries are recognised by their command path, so connect is idempotent and disconnect removes only ours.
"use strict";
const fs = require("fs");
const path = require("path");
const os = require("os");

const FILES = ["claude-hook.js", "commands.js", "link.js"];
const EVENTS = ["PostToolUse", "PostToolUseFailure"];
const MARK = "rika/claude-hook.js";

const paths = () => {
  const claude = path.join(os.homedir(), ".claude");
  return { claude, dir: path.join(claude, "rika"), settings: path.join(claude, "settings.json") };
};

function readSettings(file) {
  if (!fs.existsSync(file)) return {};
  const text = fs.readFileSync(file, "utf8");
  return text.trim() ? JSON.parse(text) : {}; // throws on invalid JSON: never overwrite what we can't read
}

const isOurs = (h) => typeof h.command === "string" && h.command.replace(/\\/g, "/").includes(MARK);

function strip(s) {
  if (!s.hooks) return;
  for (const ev of EVENTS) {
    if (!Array.isArray(s.hooks[ev])) continue;
    s.hooks[ev] = s.hooks[ev]
      .map((g) => ({ ...g, hooks: (g.hooks || []).filter((h) => !isOurs(h)) }))
      .filter((g) => g.hooks.length);
    if (!s.hooks[ev].length) delete s.hooks[ev];
  }
  if (!Object.keys(s.hooks).length) delete s.hooks;
}

function writeSettings(file, s) {
  if (fs.existsSync(file) && !fs.existsSync(file + ".rika-backup")) fs.copyFileSync(file, file + ".rika-backup");
  fs.writeFileSync(file, JSON.stringify(s, null, 2) + "\n");
}

function copyScripts(srcDir) {
  const { dir } = paths();
  fs.mkdirSync(dir, { recursive: true });
  for (const f of FILES) fs.copyFileSync(path.join(srcDir, f), path.join(dir, f));
}

function connect(srcDir) {
  const p = paths();
  const s = readSettings(p.settings);
  copyScripts(srcDir);
  strip(s);
  const command = `node "${path.join(p.dir, "claude-hook.js").replace(/\\/g, "/")}"`;
  s.hooks = s.hooks || {};
  for (const ev of EVENTS) {
    (s.hooks[ev] = s.hooks[ev] || []).push({
      matcher: "Bash|PowerShell",
      hooks: [{ type: "command", command, async: true, timeout: 15 }],
    });
  }
  fs.mkdirSync(p.claude, { recursive: true });
  writeSettings(p.settings, s);
}

function disconnect() {
  const p = paths();
  const s = readSettings(p.settings);
  strip(s);
  writeSettings(p.settings, s);
  fs.rmSync(p.dir, { recursive: true, force: true });
}

function connected() {
  try {
    const s = readSettings(paths().settings);
    return EVENTS.every((ev) => (s.hooks?.[ev] || []).some((g) => (g.hooks || []).some(isOurs)));
  } catch {
    return false;
  }
}

// Keep the copied scripts current after an extension update.
function refresh(srcDir) {
  if (connected()) copyScripts(srcDir);
}

const hasClaudeCode = () => fs.existsSync(paths().claude);

module.exports = { connect, disconnect, connected, refresh, hasClaudeCode, paths };
