// Export art/rika.px.js to the OLED: every 64x64 expression + the idle/talk animation frames,
// as MONO_HLSB (row-major, MSB first, 8 bytes/row, 512 bytes/frame). Lit = white pixel.
// Output: firmware/rika64.bin + firmware/rika64.txt ("name ms" per frame, ms = 0 for stills)
// Run:    node tools/export_rika.mjs
import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { loadProject } from "../.claude/skills/pxl-pixel-art/src/node/load.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const STILLS = ["neutral", "happy", "sad", "angry", "surprised", "sleepy", "bored", "smug", "wink", "cool", "thinking", "focused", "relaxed"];
const ANIMS = ["idle", "focusblink", "talk"];

const p = loadProject(join(ROOT, "art", "rika.px.js"));

function pack(img) {
  if (img.w !== 64 || img.h !== 64) throw new Error(`expected 64x64, got ${img.w}x${img.h}`);
  const out = Buffer.alloc(512);
  for (let y = 0; y < 64; y++)
    for (let x = 0; x < 64; x++) {
      const c = img.data[y * 64 + x];
      const lit = (c & 0xff) > 0 && (c >>> 24) > 0x80;   // opaque and bright red channel = white
      if (lit) out[y * 8 + (x >> 3)] |= 0x80 >> (x & 7);
    }
  return out;
}

const bufs = [], lines = [];
for (const n of STILLS) { bufs.push(pack(p.image(n))); lines.push(`${n} 0`); }
for (const n of ANIMS)
  p.frames(n).forEach((f, i) => { bufs.push(pack(f.img)); lines.push(`${n}_${i} ${f.ms}`); });

writeFileSync(join(ROOT, "firmware", "rika64.bin"), Buffer.concat(bufs));
writeFileSync(join(ROOT, "firmware", "rika64.txt"), lines.join("\n") + "\n");

// self-check: neutral is 25-45 % lit (v1 was ~30 %); an all-dark or all-lit frame means a colour bug
const lit = [...bufs[0]].reduce((s, b) => s + b.toString(2).split("1").length - 1, 0) / 4096;
if (lit < 0.15 || lit > 0.5) throw new Error(`neutral lit ratio ${lit.toFixed(2)} looks wrong`);
console.log(`${bufs.length} frames, ${Buffer.concat(bufs).length} bytes, neutral ${(lit * 100).toFixed(0)}% lit`);
console.log(lines.join("  "));
