// Talk to Rika: through the Rika Agent (tray app) when it's running, else straight over USB serial.
// USB: plain Node fs (no native serialport module needed). The Pico's USB CDC port ignores baud rate,
// so opening the port as a file and writing a line is enough.
"use strict";
const fs = require("fs");
const { execFile, execFileSync } = require("child_process");

const PICO_VID = "2E8A"; // Raspberry Pi
const AGENT_PIPE = String.raw`\\.\pipe\rika`;
let cached = null;

function normalize(port) {
  return process.platform === "win32" && /^COM\d+$/i.test(port) ? String.raw`\\.\ `.trim() + port.toUpperCase() : port;
}

const PS_ARGS = ["-NoProfile", "-Command",
  `Get-CimInstance Win32_PnPEntity | Where-Object { $_.PNPDeviceID -like 'USB\\VID_${PICO_VID}*' } | ForEach-Object Name`];
const PS_OPTS = { encoding: "utf8", timeout: 10000, windowsHide: true };

function fromList(out) {
  const m = out.match(/\((COM\d+)\)/);
  return m ? normalize(m[1]) : null;
}

function unixPort() {
  const dev = fs.readdirSync("/dev").find((n) => /^(ttyACM\d+|cu\.usbmodem)/.test(n));
  return dev ? "/dev/" + dev : null;
}

function findPort(override) {
  if (override) return normalize(override);
  if (!cached) cached = process.platform === "win32" ? fromList(execFileSync("powershell", PS_ARGS, PS_OPTS)) : unixPort();
  return cached;
}

// Same, without blocking the caller (the PowerShell query takes ~1 s and must not freeze VS Code).
function findPortAsync(override) {
  if (override) return Promise.resolve(normalize(override));
  if (cached) return Promise.resolve(cached);
  if (process.platform !== "win32") return Promise.resolve((cached = unixPort()));
  return new Promise((resolve) => execFile("powershell", PS_ARGS, PS_OPTS, (err, out) => {
    cached = err ? null : fromList(out || "");
    resolve(cached);
  }));
}

function write(port, line) {
  const fd = fs.openSync(port, "r+");
  try {
    fs.writeSync(fd, line + "\n");
  } finally {
    fs.closeSync(fd);
  }
}

// Synchronous direct-USB send (CLI). Throws if Rika isn't there.
function send(line, override) {
  const port = findPort(override);
  if (!port) throw new Error("Rika not found (is she plugged in?)");
  try {
    write(port, line);
  } catch (e) {
    if (e.code !== "EPERM" && e.code !== "EBUSY") {
      cached = null; // re-detect next time (unplugged or renumbered)
      throw e;
    }
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 300); // Windows can report a just-closed port busy
    write(port, line);
  }
  return port;
}

// Direct-USB send that never throws: resolves to the port, or null if Rika isn't there.
async function trySend(line, override) {
  const port = await findPortAsync(override);
  if (!port) return null;
  try {
    write(port, line);
    return port;
  } catch {
    cached = null;
    return null;
  }
}

// Hand the line to the Rika Agent. Resolves true if the agent took it, false if there's no agent.
// One retry: the agent's single pipe instance is briefly gone while it re-arms after the previous line.
async function viaAgent(line) {
  if (await agentOnce(line)) return true;
  await new Promise((r) => setTimeout(r, 120));
  return agentOnce(line);
}

function agentOnce(line, timeoutMs = 400) {
  if (process.platform !== "win32") return Promise.resolve(false);
  return new Promise((resolve) => {
    const net = require("net");
    let done = false;
    const finish = (ok) => {
      if (!done) {
        done = true;
        clearTimeout(timer);
        sock.destroy();
        resolve(ok);
      }
    };
    const sock = net.connect(AGENT_PIPE, () => sock.end(line + "\n", () => finish(true)));
    sock.on("error", () => finish(false));
    const timer = setTimeout(() => finish(false), timeoutMs);
  });
}

// Agent first, direct USB as the fallback. Resolves to "agent", the port, or null. Never throws.
async function deliver(line, override) {
  if (!override && (await viaAgent(line))) return "agent";
  return trySend(line, override);
}

// "T y mo d h mi s weekday(0=Mon)" in local time
function timeLine(d = new Date()) {
  return ["T", d.getFullYear(), d.getMonth() + 1, d.getDate(), d.getHours(), d.getMinutes(), d.getSeconds(), (d.getDay() + 6) % 7].join(" ");
}

module.exports = { findPort, findPortAsync, send, trySend, viaAgent, deliver, timeLine };
