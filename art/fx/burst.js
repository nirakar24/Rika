// Curse Form: an energy burst from her maw (a focus session done): rays punch outward, sparks fly, it all dithers away.
import { ease, rand, TAU, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Curse burst", size: [52, 56], origin: [0, 0], duration: 0.8, loop: false, fps: 12,
  rika: { x: 1, y: 2 }, options: {} };

export function draw(p, t) {
  const u = t / 0.8, cx = 26, cy = 36, fade = 1 - ease.inQuad(u);
  for (let i = 0; i < 12; i++) {                         // rays: fast out, each a different length
    const a = (i / 12) * TAU + rand(1, i) * 0.3, len = (10 + rand(2, i) * 14) * ease.outExpo(Math.min(1, u * 3));
    const r0 = 4 + 18 * ease.outQuad(u);
    p.line(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0, cx + Math.cos(a) * (r0 + len * fade), cy + Math.sin(a) * (r0 + len * fade), WHITE);
  }
  for (let i = 0; i < 10; i++) {                         // sparks thrown wide, dithering out
    const a = rand(5, i) * TAU, d = 6 + 26 * ease.outQuart(u) * (0.6 + rand(6, i) * 0.4);
    p.dot(cx + Math.cos(a) * d, cy + Math.sin(a) * d, WHITE, fade);
  }
}
