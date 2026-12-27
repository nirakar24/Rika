// Sparkles beside Rika's head: a pet, a passing build, a finished focus session.
// Glints pop in turn (grow, then shrink back to a dot) while a few motes drift out and dither away.
import { sparkle, fly, rand, TAU, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Rika sparkle", size: [24, 22], origin: [0, 0], duration: 0.9, loop: false, fps: 12,
  rika: { x: 29, y: 0 }, options: { seed: 3 } };

const GLINTS = [[16, 6, 0.0, 3], [6, 5, 0.12, 2], [19, 16, 0.22, 2], [8, 15, 0.3, 3], [13, 11, 0.45, 1]]; // x, y, delay, arm

export function draw(p, t) {
  for (const [x, y, d, s] of GLINTS) {
    const u = (t - d) / 0.42;
    if (u < 0 || u >= 1) continue;
    const arm = s * Math.sin(Math.PI * u);
    if (arm >= 0.5) sparkle(p, x, y, arm, WHITE, WHITE, 0);
    p.px(x, y, WHITE);
  }
  for (let i = 0; i < 6; i++) {                       // motes: fast out, slow drift (drag), dithering away
    const a = rand(7, i) * TAU, sp = 22 + rand(8, i) * 16;
    const [x, y] = fly(12, 11, Math.cos(a) * sp, Math.sin(a) * sp, t, 0, 5);
    const alpha = 1 - t / 0.8;
    if (alpha > 0) p.dot(x, y, WHITE, alpha);
  }
}
