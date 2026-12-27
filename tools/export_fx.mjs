// Rika's effects (art/fx/*.js, pixelfx effect modules) -> 1-bit frames for the OLED.
//   firmware/fx.bin   every frame, MONO_HLSB (rows of ceil(w/8) bytes, MSB = leftmost pixel), back to back
//   firmware/fx.txt   one line per effect: name w h x y frames frame_ms loop offset
//   art/review/fx_sheet.png   every frame of every effect, 4x, for judging them
// A pixel is lit when the composited effect is mostly opaque and bright (pixelfx's dithered alpha survives as
// real on/off pixels). Run (repo root): node --no-warnings tools/export_fx.mjs
import { readdirSync, writeFileSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import { dirname, join } from "node:path";
import { createFrame, clearFrame, createFx, composite } from "../.claude/skills/pixelfx/src/core/index.js";
import { encodePNG } from "../.claude/skills/pixelfx/tools/lib/png.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const FX = join(ROOT, "art", "fx");
const ORDER = ["sparkle", "sweat", "shock", "zzz", "notes"];   // (also every other file in art/fx)
const names = [...new Set([...ORDER, ...readdirSync(FX).filter((f) => f.endsWith(".js")).map((f) => f.slice(0, -3))])];

const bin = [], txt = [], sheet = [];
let offset = 0;
for (const name of names) {
  const mod = await import(pathToFileURL(join(FX, name + ".js")).href);
  const m = mod.meta, [w, h] = m.size, fps = m.fps ?? 10;
  const n = Math.max(1, Math.round(m.duration * fps));          // a one-shot's frame at t = duration is empty
  const fx = createFx(mod, { x: m.origin[0], y: m.origin[1] });
  const frame = createFrame(w, h), rgba = new Uint8ClampedArray(w * h * 4), rb = (w + 7) >> 3;
  const frames = [];
  for (let i = 0; i < n; i++) {
    if (i) fx.update(1 / fps);
    clearFrame(frame);
    fx.draw(frame);
    composite(frame, rgba, null);
    const bits = new Uint8Array(rb * h), px = [];
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const k = (y * w + x) * 4;
        const on = rgba[k + 3] >= 128 && Math.max(rgba[k], rgba[k + 1], rgba[k + 2]) >= 128;
        if (on) bits[y * rb + (x >> 3)] |= 0x80 >> (x & 7);
        px.push(on);
      }
    bin.push(bits);
    frames.push(px);
  }
  const { x, y } = m.rika ?? { x: 0, y: 0 };
  txt.push(`${name} ${w} ${h} ${x} ${y} ${n} ${Math.round(1000 / fps)} ${m.loop ? 1 : 0} ${offset}`);
  offset += rb * h * n;
  sheet.push({ name, w, h, frames, lit: frames.map((f) => f.filter(Boolean).length) });
}
writeFileSync(join(ROOT, "firmware", "fx.bin"), Buffer.concat(bin.map((b) => Buffer.from(b))));
writeFileSync(join(ROOT, "firmware", "fx.txt"), txt.join("\n") + "\n");

// preview: one row per effect, frames left to right, 4x, a dim cell outline so empty frames still show
const Z = 4, GAP = 3, cols = Math.max(...sheet.map((s) => s.frames.length));
const cw = Math.max(...sheet.map((s) => s.w)), ch = Math.max(...sheet.map((s) => s.h));
const W = cols * (cw + GAP) * Z, H = sheet.length * (ch + GAP) * Z, img = new Uint8ClampedArray(W * H * 4);
const put = (x, y, v) => { const k = (y * W + x) * 4; img[k] = img[k + 1] = img[k + 2] = v; img[k + 3] = 255; };
sheet.forEach((s, r) => s.frames.forEach((f, c) => {
  const ox = c * (cw + GAP) * Z, oy = r * (ch + GAP) * Z;
  for (let y = 0; y < s.h * Z; y++) for (let x = 0; x < s.w * Z; x++) {
    const on = f[Math.floor(y / Z) * s.w + Math.floor(x / Z)];
    const edge = x === 0 || y === 0 || x === s.w * Z - 1 || y === s.h * Z - 1;
    put(ox + x, oy + y, on ? 255 : edge ? 60 : 0);
  }
}));
writeFileSync(join(ROOT, "art", "review", "fx_sheet.png"), encodePNG(W, H, img));
for (const s of sheet) console.log(`${s.name.padEnd(8)} ${s.w}x${s.h}  ${s.frames.length} frames  lit px: ${s.lit.join(" ")}`);
console.log(`${names.length} effects, ${offset} bytes -> firmware/fx.bin`);
