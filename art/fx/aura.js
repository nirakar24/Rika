// Curse Form: a cursed-energy ring bursting out around her crest (her "sparkle": a pet, a passing build, a session done).
// The ring swells and thins into dither while short wisps fly off it. Drawn over her portrait: only lit pixels show.
import { ease, rand, TAU, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Curse aura", size: [44, 44], origin: [0, 0], duration: 1.0, loop: false, fps: 10,
  rika: { x: 5, y: 4 }, options: {} };

export function draw(p, t) {
  const u = t / 1.0, cx = 22, cy = 22;
  const r = 9 + 13 * ease.outQuart(u), fade = 1 - ease.inQuad(u);
  for (let a = 0; a < TAU; a += 0.06) {                 // the ring, wobbling, thinning into dither as it grows
    const rr = r + Math.sin(a * 5 + u * 9) * 1.5;
    p.dot(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr, WHITE, fade);
  }
  for (let i = 0; i < 7; i++) {                           // wisps thrown off the ring
    const a = rand(3, i) * TAU, d = r + 2 + 8 * ease.outQuad(u), len = 3 * fade;
    if (len < 0.8) continue;
    p.line(cx + Math.cos(a) * d, cy + Math.sin(a) * d, cx + Math.cos(a + 0.25) * (d + len), cy + Math.sin(a + 0.25) * (d + len), WHITE);
  }
}
