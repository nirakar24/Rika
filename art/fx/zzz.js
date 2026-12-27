// Drifting z's while Rika sleeps: each one rises, sways, grows a little and dithers out. Seamless loop.
import { cycle, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Rika zzz", size: [14, 18], origin: [0, 0], duration: 3.0, loop: true, fps: 6,
  rika: { x: 38, y: 0 }, options: { seed: 5 } };

function z(p, x, y, s, a) {                            // a z glyph, s px wide
  for (let i = 0; i < s; i++) {
    p.dot(x + i, y, WHITE, a);
    p.dot(x + i, y + s - 1, WHITE, a);
    p.dot(x + s - 1 - i, y + i, WHITE, a);
  }
}

export function draw(p, t, o) {
  cycle(t, 3.0, 2, o.seed, 2.6, (age, L, g, i) => {
    const u = age / L;
    const s = u < 0.45 ? 4 : 5;
    const x = (i ? 6 : 0) + 3 * u + Math.sin(u * Math.PI * 2 + i * 2) * 1.2, y = 12 - 11 * u;
    const a = u < 0.15 ? u / 0.15 : u > 0.7 ? (1 - u) / 0.3 : 1;
    z(p, Math.round(x), Math.round(y), s, a);
  });
}
