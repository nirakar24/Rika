// Curse Form: glitch static tearing across her (a failed build, a heads-up): bars and broken scan lines, dying out.
import { rand, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Curse static", size: [50, 48], origin: [0, 0], duration: 0.6, loop: false, fps: 12,
  rika: { x: 2, y: 8 }, options: {} };

export function draw(p, t) {
  const f = Math.floor(t * 12), left = 1 - t / 0.6;
  const n = Math.round(9 * left);
  for (let i = 0; i < n; i++) {                          // a new scatter every frame: torn bars of different lengths
    const y = Math.floor(rand(f, i, 1) * 48), x = Math.floor(rand(f, i, 2) * 40), w = 3 + Math.floor(rand(f, i, 3) * 14);
    for (let k = 0; k < w; k++) if (rand(f, i, 4 + k) < 0.85) p.px(x + k, y, WHITE);
  }
  if (f % 2 === 0 && left > 0.3) for (let x = 0; x < 50; x += 2) p.px(x, Math.floor(rand(f, 99) * 48), WHITE);   // a scan line
}
