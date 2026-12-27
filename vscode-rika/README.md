# Rika: Desk Companion

Connects VS Code to **Rika**, the little desk companion on your desk, over USB.

- **Your code passes:** she cheers. **It fails:** she's sad, or a little judgy.
- Works with **tasks** (Terminal → Run Task, build tasks) and with **terminal commands** that look like a build, test or run: `python`, `node`, `npm`, `pytest`, `cargo`, `make`, `g++`, `javac`, `go`, `dotnet` and more. Everyday commands like `ls`, `cd` and `git` are ignored, and so are commands you stop with Ctrl-C.
- Keeps her **clock** in sync. It syncs when VS Code starts and every 30 minutes.
- Status bar: **♥ Rika** means she's connected. Click it and she says hi.

## Claude Code
Run **Rika: Connect Claude Code**, or accept the prompt the first time VS Code starts. After that, Rika reacts when Claude Code runs your builds and tests, in every project. She reacts with her face only and never beeps, so Claude's many runs don't get noisy.
- It adds one hook to `~/.claude/settings.json` (merged in; your other settings and hooks are kept, with a backup at `settings.json.rika-backup`). The hook's scripts go in `~/.claude/rika/`.
- Claude's quick helper commands (`node -e`, `python -c`, board flashing) are ignored.
- Needs Node.js on your PATH. **Rika: Disconnect Claude Code** removes exactly what was added.

## Settings
- `rika.port`: force a port (e.g. `COM11`). By default she's found automatically.
- `rika.commandPattern`: your own regex for which terminal commands count.

## Commands
`Rika: Say hello` · `Rika: Test a passing build` · `Rika: Test a failing build` · `Rika: Sync clock`
