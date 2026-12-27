// Shock lines around Rika's head: a system heads-up. Three strokes burst outward, jitter, and pull back.
import { ease, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Rika shock", size: [16, 15], origin: [0, 0], duration: 0.7, loop: false, fps: 12,
  rika: { x: 33, y: 0 }, options: {} };

const RAYS = [-Math.PI * 2 / 3, -Math.PI / 2, -Math.PI / 3];   // a fan of strokes above the anchor

export function draw(p, t) {
  const u = t / 0.7;
  const out = ease.outQuart(Math.min(1, u * 2.2));     // burst out fast
  const len = 4 * (1 - ease.inQuad(u));                // then the strokes shrink away
  if (len < 1) return;
  const jx = t < 0.25 ? (Math.floor(t * 40) % 2 ? 1 : -1) : 0;   // a quick shake
  for (const a of RAYS) {
    const r0 = 2 + 4 * out, r1 = r0 + len;
    p.line(8 + jx + Math.cos(a) * r0, 14 + Math.sin(a) * r0, 8 + jx + Math.cos(a) * r1, 14 + Math.sin(a) * r1, WHITE);
  }
}
