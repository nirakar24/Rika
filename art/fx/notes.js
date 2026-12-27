// Music notes floating up beside Rika while a song plays (and a burst when the song changes). Seamless loop.
import { cycle, WHITE } from "../../.claude/skills/pixelfx/src/core/index.js";

export const meta = { name: "Rika notes", size: [14, 20], origin: [0, 0], duration: 2.4, loop: true, fps: 6,
  rika: { x: 38, y: 0 }, options: { seed: 9 } };

const NOTE = ["..##", "..#.", "..#.", "###.", "###."];   // an eighth note

export function draw(p, t, o) {
  cycle(t, 2.4, 2, o.seed, 2.0, (age, L, g, i) => {
    const u = age / L;
    const x = (i ? 7 : 1) + 3 * u + Math.sin(u * Math.PI * 3 + i * 2) * 1.2, y = 14 - 13 * u;
    const a = u < 0.15 ? u / 0.15 : u > 0.75 ? (1 - u) / 0.25 : 1;
    NOTE.forEach((row, ry) => [...row].forEach((c, rx) => { if (c === "#") p.dot(Math.round(x) + rx, Math.round(y) + ry, WHITE, a); }));
  });
}
