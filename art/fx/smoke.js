// Curse Form: vanish smoke rising as she dissolves into sleep: dithered puffs that swell, drift up and thin away.
import { ease, rand, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Curse smoke", size: [48, 44], origin: [0, 0], duration: 1.4, loop: false, fps: 10,
  rika: { x: 4, y: 14 }, options: {} };

export function draw(p, t) {
  const u = t / 1.4;
  for (let i = 0; i < 7; i++) {
    const d = rand(9, i) * 0.35, v = Math.max(0, (u - d) / (1 - d));   // each puff starts a little later
    if (v <= 0 || v >= 1) continue;
    const x = 8 + rand(3, i) * 32 + Math.sin(v * 5 + i) * 3, y = 38 - 30 * ease.outQuad(v);
    const r = 3 + 6 * v, a = 0.7 * (1 - ease.inQuad(v));
    for (let yy = -r; yy <= r; yy++)                     // a soft puff: dithered, thinner at the edge
      for (let xx = -r; xx <= r; xx++) {
        const q = (xx * xx + yy * yy) / (r * r);
        if (q <= 1) p.dot(x + xx, y + yy, WHITE, a * (1 - q * 0.7));
      }
  }
}
