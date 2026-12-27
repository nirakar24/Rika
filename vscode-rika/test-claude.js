// node vscode-rika/test-claude.js : connect/disconnect against a throwaway home folder
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const assert = require("assert");

const home = fs.mkdtempSync(path.join(os.tmpdir(), "rika-home-"));
process.env.USERPROFILE = process.env.HOME = home; // os.homedir() reads these
const claude = require("./claude");
const { settings, dir } = claude.paths();
const read = () => JSON.parse(fs.readFileSync(settings, "utf8"));

// existing user settings with an unrelated hook must survive
fs.mkdirSync(path.dirname(settings), { recursive: true });
const mine = { model: "opus", hooks: { PostToolUse: [{ matcher: "Write", hooks: [{ type: "command", command: "prettier" }] }] } };
fs.writeFileSync(settings, JSON.stringify(mine));

assert(!claude.connected());
claude.connect(__dirname);
claude.connect(__dirname);                                     // twice: still one entry each
let s = read();
assert.equal(s.model, "opus");
assert.equal(s.hooks.PostToolUse.length, 2);                   // prettier + ours
assert.equal(s.hooks.PostToolUseFailure.length, 1);
assert(claude.connected());
assert(fs.existsSync(path.join(dir, "claude-hook.js")) && fs.existsSync(path.join(dir, "link.js")));
assert(fs.existsSync(settings + ".rika-backup"));

claude.disconnect();
s = read();
assert.deepEqual(s, mine);                                     // exactly back to what the user had
assert(!claude.connected() && !fs.existsSync(dir));

fs.writeFileSync(settings, "{ not json");                      // unreadable settings: refuse, don't clobber
assert.throws(() => claude.connect(__dirname));
assert.equal(fs.readFileSync(settings, "utf8"), "{ not json");

fs.rmSync(home, { recursive: true, force: true });
console.log("claude connect ok");
