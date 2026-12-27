// A sweat drop at Rika's temple: a failed build. It beads, slides down, and dithers away.
import { ease, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Rika sweat", size: [7, 16], origin: [0, 0], duration: 1.4, loop: false, fps: 10,
  rika: { x: 41, y: 14 }, options: {} };

const DROP = ["..#..", ".#.#.", "#...#", "#...#", ".###."];

export function draw(p, t) {
  const appear = Math.min(1, t / 0.2);                // bead up
  const y = 1 + 10 * ease.inQuad(Math.max(0, (t - 0.2) / 1.0));   // then slide, speeding up
  const fade = t > 1.0 ? 1 - (t - 1.0) / 0.4 : 1;    // dither away at the end
  const a = Math.max(0, Math.min(appear, fade));
  if (a <= 0) return;
  DROP.forEach((row, ry) => [...row].forEach((c, rx) => { if (c === "#") p.dot(1 + rx, y + ry, WHITE, a); }));
}
