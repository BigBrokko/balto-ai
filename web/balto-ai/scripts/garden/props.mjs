import { hash } from "./engine.mjs";
const pick = (p, x, y, z, t = 0) =>
  p[Math.max(0, Math.min(p.length - 1, Math.floor((t * 0.5 + 0.5) * p.length + (hash(x, y, z) - 0.5) * 1.6)))];
export const LEAF = ["#2c6b3f", "#3b8a48", "#56a84f", "#7cc45a"];
export function blob(g, cx, cy, cz, rx, ry, rz, pal, rough = 0.28) {
  for (let y = Math.floor(cy - ry); y <= cy + ry; y++)
    for (let z = Math.floor(cz - rz); z <= cz + rz; z++)
      for (let x = Math.floor(cx - rx); x <= cx + rx; x++) {
        const d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 + ((z + 0.5 - cz) / rz) ** 2;
        if (d <= 1 - rough * hash(x >> 1, y >> 1, z >> 1)) g.set(x, y, z, pick(pal, x >> 1, y >> 1, z >> 1, (y - cy) / ry), 0, 0.06);
      }
}
export function tree(g, x, y, z, h, r, pal = LEAF) {
  g.next();
  g.cyl(x, y, z, Math.max(2, r * 0.16), h, "#7a4a2c", 0, 0.25);
  for (const [a, b] of [
    [-3, 0],
    [3, 1],
    [0, -3],
    [1, 3],
  ])
    g.box(x + a, y, z + b, 2, 2, 2, "#6b3f26");
  g.next();
  blob(g, x, y + h + r * 0.35, z, r, r * 0.8, r, pal);
  blob(g, x - r * 0.55, y + h, z + r * 0.3, r * 0.62, r * 0.5, r * 0.62, pal);
  blob(g, x + r * 0.6, y + h + 1, z + r * 0.1, r * 0.6, r * 0.5, r * 0.6, pal);
}
export function pine(g, x, y, z, h, r, pal = LEAF, lights) {
  g.next();
  g.cyl(x, y, z, 2, h * 0.25, "#6b3f26", 0, 0.2);
  g.next();
  const n = 4;
  for (let i = 0; i < n; i++) {
    const y0 = y + h * 0.18 + i * h * 0.2,
      rr = r * (1 - i * 0.21);
    for (let b = 0; b < h * 0.26; b++) {
      const q = rr * (1 - (b / (h * 0.26)) * 0.75);
      for (let c = -q; c <= q; c++)
        for (let a = -q; a <= q; a++)
          if (a * a + c * c <= q * q * (1 - 0.25 * hash((x + a) | 0, b | 0, (z + c) | 0)))
            g.set(x + a, y0 + b, z + c, pick(pal, (x + a) | 0, b | 0, (z + c) | 0, (b / (h * 0.26)) * 1.7 - 0.9));
    }
  }
  if (lights)
    for (let i = 0; i < 46; i++) {
      const t = hash(i, 3, 1),
        a = i * 2.4,
        q = r * (1 - t * 0.82);
      g.set(x + Math.cos(a) * q, y + h * 0.2 + t * h * 0.75, z + Math.sin(a) * q, ["#ff5a4d", "#ffd34d", "#5fd0ff"][i % 3], 70, 0);
    }
}
export function bowl(g, x, y, z, col, fill, r = 7) {
  g.next();
  g.cyl(x, y, z, r, 4, col);
  for (let a = -r; a <= r; a++)
    for (let c = -r; c <= r; c++)
      if (a * a + c * c < (r - 2) ** 2) {
        g.del(x + a, y + 3, z + c);
        g.set(x + a, y + 2, z + c, fill, 0, 0.35);
      }
}
export function flower(g, x, y, z, c, h = 3) {
  for (let b = 0; b < h; b++) g.set(x, y + b, z, "#3f8f45");
  g.set(x, y + h, z, c, 0, 0);
  g.set(x + 1, y + h, z, c, 0, 0);
  g.set(x, y + h + 1, z, c, 0, 0);
  g.set(x, y + h, z + 1, "#ffe07a", 0, 0);
}
export function rock(g, x, y, z, r, col = "#8d93a3") {
  g.next();
  for (let b = -r; b <= r; b++)
    for (let c = -r; c <= r; c++)
      for (let a = -r; a <= r; a++)
        if ((a / r) ** 2 + (b / (r * 0.75)) ** 2 + (c / (r * 0.85)) ** 2 <= 1 - 0.2 * hash((x + a) >> 1, (y + b) >> 1, (z + c) >> 1))
          g.set(x + a, y + b, z + c, col);
}
