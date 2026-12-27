// Rika for VS Code: tells the desk companion when your code passes or fails, and keeps her clock right.
//   - tasks (Run Task / build tasks): exit code 0 = pass, else fail
//   - terminal commands (needs shell integration, on by default): only commands that look like
//     builds/tests/runs count (python, node, npm, pytest, cargo, make, ...), so `ls` or `cd` don't
//   - Ctrl-C'd commands are ignored
//   - clock: a heartbeat sends the time every 15 s, so after a replug (the Pico forgets the time
//     without its RTC module) the clock is back within ~15 s. Lookups run async: VS Code never freezes.
"use strict";
const vscode = require("vscode");
const rika = require("./link");

const { isBuild } = require("./commands");

const INTERRUPTED = new Set([130, -1073741510, 3221225786]); // Ctrl-C on Unix / Windows

function activate(ctx) {
  const cfg = () => vscode.workspace.getConfiguration("rika");
  const status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
  status.command = "rika.hello";
  status.show();
  ctx.subscriptions.push(status);

  // via = "agent" (the Rika Agent tray app relays it), a port (direct USB), or null
  function showConnected(via) {
    status.text = via ? "$(smiley) Rika" : "$(circle-slash) Rika";
    status.tooltip = via === "agent" ? "Rika is connected (through Rika Agent)"
      : via ? `Rika is connected (${via.replace("\\\\.\\", "")})` : "Rika isn't connected (is she plugged in?)";
  }
  // Agent first, direct USB as the fallback. Resolves true if she got it; never throws.
  const send = (line) => rika.deliver(line, cfg().get("port") || undefined).then((via) => {
    showConnected(via);
    return !!via;
  });
  const result = (code) => {
    if (code === undefined || INTERRUPTED.has(code)) return;
    send(code === 0 ? "E pass" : "E fail");
  };

  let beating = false;
  const heartbeat = async () => {
    if (beating) return;                       // a slow port lookup must not pile up
    beating = true;
    try {
      await send(rika.timeLine());
    } finally {
      beating = false;
    }
  };
  heartbeat();
  const timer = setInterval(heartbeat, 15 * 1000);
  ctx.subscriptions.push({ dispose: () => clearInterval(timer) });

  ctx.subscriptions.push(vscode.tasks.onDidEndTaskProcess((e) => result(e.exitCode)));

  if (vscode.window.onDidEndTerminalShellExecution) {
    ctx.subscriptions.push(vscode.window.onDidEndTerminalShellExecution((e) => {
      if (isBuild(e.execution.commandLine?.value || "", cfg().get("commandPattern"))) result(e.exitCode);
    }));
  }

  // ---- Claude Code: Rika reacts (silently) when Claude runs your builds/tests
  const claude = require("./claude");
  const connectClaude = () => {
    try {
      require("child_process").execFileSync("node", ["-v"], { windowsHide: true, timeout: 5000 });
    } catch {
      vscode.window.showErrorMessage("Rika needs Node.js on your PATH for the Claude Code hook (https://nodejs.org).");
      return;
    }
    try {
      claude.connect(ctx.extensionPath);
      vscode.window.showInformationMessage("Rika is connected to Claude Code. She'll react when Claude runs your builds and tests (restart open Claude Code sessions).");
    } catch (e) {
      vscode.window.showErrorMessage(`Couldn't update ${claude.paths().settings}: ${e.message}. Nothing was changed.`);
    }
  };
  try {
    claude.refresh(ctx.extensionPath); // keep ~/.claude/rika/ in step with this extension version
  } catch {}
  if (claude.hasClaudeCode() && !claude.connected() && !ctx.globalState.get("claudePromptDone")) {
    vscode.window.showInformationMessage("Claude Code found. Let Rika react when Claude runs your builds and tests?", "Connect", "Not now")
      .then((pick) => {
        ctx.globalState.update("claudePromptDone", true);
        if (pick === "Connect") connectClaude();
      });
  }

  const cmd = (id, fn) => ctx.subscriptions.push(vscode.commands.registerCommand(id, fn));
  cmd("rika.connectClaude", connectClaude);
  cmd("rika.disconnectClaude", () => {
    try {
      claude.disconnect();
      vscode.window.showInformationMessage("Rika is disconnected from Claude Code.");
    } catch (e) {
      vscode.window.showErrorMessage(`Couldn't update ${claude.paths().settings}: ${e.message}`);
    }
  });
  cmd("rika.hello", () => send("S Hi! I'm here.").then((ok) => ok || vscode.window.showWarningMessage(status.tooltip)));
  cmd("rika.testPass", () => send("E pass"));
  cmd("rika.testFail", () => send("E fail"));
  cmd("rika.syncTime", () => send(rika.timeLine()));
}

function deactivate() {}

module.exports = { activate, deactivate };
