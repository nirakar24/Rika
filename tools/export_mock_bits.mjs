// Dump the approved mockup screens (art/ui.px.js) as bit rows, for tools/ui_preview.py to diff against.
import { writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { loadProject } from "../.claude/skills/pxl-pixel-art/src/node/load.ts";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const p = loadProject(join(ROOT, "art", "ui.px.js"));
const out = {};
for (const n of ["r01_home", "r02_working", "r03_focus", "r04_break", "r07_notify", "r09_sleep",
  "r01b_date", "r01c_today", "r01d_build", "r01e_system", "r11_alert", "r01f_music", "r14_focus_idle",
  "p_music", "p_music_skip", "p_system", "p_stats", "p_settings", "p_settings_edit",
  "p_settings_end", "p_play", "p_form", "s_studio", "s_studio_anim", "b_power", "b_init", "b_reveal_girl", "b_reveal_curse",
  "cs_home", "cs_focus", "cs_notify", "cs_alert", "cs_sleep", "r15_phone", "r16_call"]) {
  const im = p.image(n);
  out[n] = Array.from({ length: im.h }, (_, y) => {
    let v = 0n;
    for (let x = 0; x < im.w; x++) {
      const c = im.data[y * im.w + x];
      if ((c & 0xff) > 0x80 && c >>> 24 > 0x80) v |= 1n << BigInt(im.w - 1 - x);
    }
    return v.toString();
  });
}
mkdirSync(join(ROOT, "tools", "out"), { recursive: true });
writeFileSync(join(ROOT, "tools", "out", "mock_bits.json"), JSON.stringify(out).replace(/"(\d+)"/g, "$1"));
console.log("mock bits for", Object.keys(out).length, "screens");
