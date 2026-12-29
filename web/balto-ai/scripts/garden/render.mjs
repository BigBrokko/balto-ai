import fs from "node:fs";
import { Grid, render, png, hash, noise } from "./engine.mjs";
import * as P from "./props.mjs";

// Tekent de tuin uit api/world/garden.json als voxelwereld. Draai dit opnieuw na een wijziging aan de kaart:
//   npm run garden
const here = (p) => new URL(p, import.meta.url);
const OUT = "../../public/world/";
// 14 voxels en dus 28 pixels per tegel; rond de kaart blijft een rand gras voor brede schermen
const W = 1000,
  H = 560,
  TILE = 28,
  FADE = 24;

function garden(WIN) {
  const map = JSON.parse(fs.readFileSync(here("../../../../api/world/garden.json"), "utf8"));
  const G = map.layers.find((l) => l.name === "ground").data,
    T = 14,
    MX = 84,
    MZ = 32,
    Y = 5,
    g = new Grid(24 * T + MX * 2, 70, 16 * T + MZ * 2);
  const X = (t) => MX + t * T,
    Z = (t) => MZ + t * T;
  const tile = (x, z) => {
    const a = Math.floor((x - MX) / T),
      b = Math.floor((z - MZ) / T);
    return a < 0 || b < 0 || a > 23 || b > 15 ? 0 : G[b * 24 + a];
  };
  const isP = (x, z) => {
    const q = tile(x, z);
    return q === 4 || q === 5;
  };
  // paden met een licht rafelige rand
  const path = (x, z) => {
    const w = (noise(x, z, 7) - 0.5) * 5;
    let n = 0;
    for (const [a, b] of [
      [2.4 + w * 0.5, 0],
      [-2.4 - w * 0.5, 0],
      [0, 2.4 + w * 0.5],
      [0, -2.4 - w * 0.5],
      [0, 0],
    ])
      if (isP(x + a, z + b)) n++;
    return n >= 4;
  };
  const pond = (x, z) => ((x - X(16)) / 16) ** 2 + ((z - Z(12.95)) / 12.5) ** 2 + (noise(x, z, 9) - 0.5) * 0.3;
  const grass = WIN ? ["#d3e0ee", "#dde8f3", "#e8f0f8"] : ["#529a44", "#5faa4b", "#6db653"];
  g.obj = 1;
  for (let z = 0; z < g.nz; z++)
    for (let x = 0; x < g.nx; x++) {
      g.obj = 1;
      g.box(x, 0, z, 1, Y - 1, 1, "#7a5233");
      const n = noise(x, z, 16),
        out = tile(x, z) === 0;
      let c = n > 0.56 ? grass[2] : n > 0.42 ? grass[1] : grass[0];
      if (out && !WIN) c = n > 0.5 ? "#5fae4d" : "#549e45";
      const p = pond(x, z);
      if (p < 1) {
        g.del(x, Y - 2, z, 1, 2, 1);
        const ice = WIN;
        g.set(x, Y - 3, z, ice ? (p < 0.5 ? "#a9d8ee" : "#c6e8f6") : p < 0.45 ? "#2f93d2" : p < 0.75 ? "#43a9df" : "#69c6ec", 0, 0.07);
        if (hash(x >> 2, 5, z) > 0.94) g.set(x, Y - 3, z, "#eafaff");
      } else if (p < 1.28) {
        g.set(x, Y - 1, z, WIN ? "#e8eef6" : "#e2cb93");
        if (hash(x >> 1, 9, z >> 1) > 0.6) g.box(x, Y, z, 1, 1 + (hash(x >> 1, 2, z >> 1) > 0.6), 1, WIN ? "#c2cbd9" : "#a3a9b6");
      } else if (path(x, z)) {
        const h = hash(x >> 1, 2, z >> 1);
        g.set(x, Y - 1, z, WIN ? (h > 0.8 ? "#c9b79c" : "#d9c9b0") : h > 0.86 ? "#c0925f" : h > 0.7 ? "#cfa36e" : "#dcb47f");
        if (WIN && noise(x + 40, z, 8) + hash(x, 6, z) * 0.25 > 0.72) g.set(x, Y - 1, z, "#e3ebf4");
        if (hash(x, 3, z) > 0.992) g.set(x, Y, z, "#a5a2a8");
      } else {
        g.set(x, Y - 1, z, c, 0, 0.06);
        g.c[g.i(x, Y, z)] = 0;
        const near = path(x + 2, z) || path(x - 2, z) || path(x, z + 2) || path(x, z - 2);
        if (hash(x, 8, z) > (WIN ? 0.985 : near ? 0.72 : 0.945)) g.set(x, Y, z, WIN ? "#ffffff" : near ? "#5aa648" : "#8bd263");
        if (!WIN && !near && !(x > X(14) && x < X(15.6) && z > Z(12.4) && z < Z(14)) && hash(x, 4, z) > 0.9935)
          P.flower(g, x, Y, z, ["#ffffff", "#ff8fb0", "#ffd84d", "#b79bff"][Math.floor(hash(z, 4, x) * 4)], 2);
      }
    }
  // objecten met diepte: voorwerpen met de rij waar ze op de grond staan
  const objs = [];
  const O = (z, f) => {
    const a = g.obj + 1;
    f();
    objs.push({ a, b: g.obj, z });
  };
  const bare = new Set();
  const snow = (a, b) => {
    if (!WIN) return;
    for (let y = g.ny - 2; y >= Y; y--)
      for (let z = 0; z < g.nz; z++)
        for (let x = 0; x < g.nx; x++) {
          const i = g.i(x, y, z);
          if (
            g.o[i] >= a &&
            g.o[i] <= b &&
            !bare.has(g.o[i]) &&
            g.c[i] &&
            !g.c[g.i(x, y + 1, z)] &&
            !g.e[i] &&
            noise(x * 2 + y, z * 2, 7) > 0.27
          ) {
            const o = g.obj;
            g.obj = g.o[i];
            g.set(x, y, z, "#eef4fb", 0, 0.04);
            g.obj = o;
          }
        }
  };
  const fenceH = (z) => {
    g.next();
    for (let x = X(0) + 6; x <= X(24) - 6; x++) {
      for (const b of [3, 8]) g.box(x, Y + b, z, 1, 2, 1, "#b9824d");
      if ((x - X(0) - 6) % 8 < 4) g.box(x, Y, z + 1, 1, (x - X(0) - 6) % 8 === 1 || (x - X(0) - 6) % 8 === 2 ? 13 : 12, 2, "#d9a869");
    }
  };
  const fenceV = (x) => {
    g.next();
    for (let z = Z(0) + 10; z <= Z(16) - 6; z++) {
      for (const b of [3, 8]) g.box(x, Y + b, z, 1, 2, 1, "#b9824d");
      if ((z - Z(0) - 10) % 10 < 3) g.box(x - 1, Y, z, 3, 12, 1, "#d9a869");
    }
  };
  const posts = () => {
    for (const [x, z] of [
      [X(0.5), Z(0) + 9],
      [X(23.5), Z(0) + 9],
      [X(0.5), Z(16) - 7],
      [X(23.5), Z(16) - 7],
    ]) {
      g.next();
      g.box(x - 3, Y, z - 1, 6, 16, 6, "#9c6739");
      g.box(x - 4, Y + 16, z - 2, 8, 2, 8, "#c98e54");
    }
  };
  O(0, () => {
    fenceH(Z(0) + 10);
    fenceV(X(0.5));
    fenceV(X(23.5));
  });
  O(15.6, () => fenceH(Z(16) - 6));
  O(15.7, posts);
  // hok op tegels 2-3 / 2-3
  O(4, () => {
    const x = X(2) - 1,
      z = Z(2) + 8,
      w = 30,
      h = 15,
      d = 19,
      zf = z + d;
    g.next();
    for (let b = 0; b < h; b++) g.box(x, Y + b, z, w, 1, d, b % 4 === 3 ? "#8a5932" : "#b27742", 0, 0.12);
    for (let b = 0; b < 12; b++)
      for (let a = -6; a < 6; a++)
        if (b < 7 || (a + 0.5) ** 2 + (b - 6) ** 2 <= 36) {
          g.del(x + 15 + a, Y + b, zf - 9, 1, 1, 9);
          g.set(x + 15 + a, Y + b, zf - 10, "#2a1712");
          g.box(x + 15 + a, Y - 1, zf - 9, 1, 1, 9, "#4a2c1c");
        }
    g.next();
    for (let b = 0; b < 19; b++) {
      const l = x - 3 + b,
        r = x + w + 3 - b;
      if (r <= l) break;
      for (let c = -2; c < d + 3; c++)
        for (let k = 0; k < 3; k++) {
          const cc = (b >> 1) % 2 ? "#cf4a3e" : "#b23a33";
          g.set(l + k, Y + h - 2 + b, z + c, cc);
          g.set(r - 1 - k, Y + h - 2 + b, z + c, cc);
        }
      if (b > 2) g.box(l + 3, Y + h - 2 + b, z + 1, Math.max(0, r - l - 6), 1, d - 1, b % 4 === 3 ? "#8a5932" : "#b27742");
    }
    g.next();
    g.box(x + 9, Y + h + 1, zf, 12, 5, 1, "#f2dfae");
    for (const a of [11, 14, 17]) g.box(x + a, Y + h + 3, zf + 1, 2, 1, 1, "#7a4a2c");
  });
  O(4, () => {
    g.next();
    const cx = X(4.5) + 2,
      cz = Z(3.5) + 1;
    for (let z = -8; z <= 8; z++)
      for (let x = -10; x <= 10; x++) {
        const q = (x / 10) ** 2 + (z / 7.5) ** 2;
        if (q <= 1) g.box(cx + x, Y, cz + z, 1, q > 0.62 ? 4 : 2, 1, q > 0.62 ? "#c4493d" : "#f3dcae");
      }
  });
  O(4, () => P.bowl(g, X(8.5), Y, Z(3.5) + 2, "#3f6fd8", "#a8683a", 6));
  O(4, () => P.bowl(g, X(11.5), Y, Z(3.5) + 2, "#3f6fd8", "#7fd4ff", 6));
  for (let i = g.obj - 2; i <= g.obj; i++) bare.add(i);
  O(4, () => {
    const x = X(18) - 5,
      z = Z(3) + 7;
    g.next();
    g.box(x + 1, Y, z, 2, 22, 2, "#6b3f26");
    g.box(x + 21, Y, z, 2, 22, 2, "#6b3f26");
    g.next();
    g.box(x - 1, Y + 7, z + 1, 26, 18, 2, "#8d5a34");
    g.box(x + 1, Y + 9, z + 3, 22, 14, 1, "#d9ab6b");
    g.next();
    for (const [a, b, w, h, c] of [
      [2, 3, 6, 8, "#fffdf2"],
      [10, 5, 6, 7, "#ffd86b"],
      [17, 2, 5, 8, "#bfe3ff"],
      [10, 0, 5, 4, "#ff9db0"],
    ]) {
      g.box(x + 1 + a, Y + 9 + b, z + 4, w, h, 1, c, 0, 0.04);
      g.set(x + 1 + a + (w >> 1), Y + 9 + b + h - 1, z + 5, "#d94a3d");
    }
    g.next();
    g.box(x - 3, Y + 25, z - 2, 30, 2, 8, "#cf4a3e");
    g.box(x - 3, Y + 27, z, 30, 1, 4, "#b23a33");
  });
  O(11, () => {
    const x = X(20) + 1,
      z = Z(10) + 2;
    g.next();
    g.box(x + 1, Y, z + 1, 2, 3, 2, "#3a3340");
    g.box(x + 10, Y, z + 1, 2, 3, 2, "#3a3340");
    g.box(x + 1, Y, z + 7, 2, 3, 2, "#3a3340");
    g.box(x + 10, Y, z + 7, 2, 3, 2, "#3a3340");
    g.box(x, Y + 3, z, 13, 21, 10, "#cf3f3a");
    g.next();
    g.box(x + 1, Y + 18, z + 10, 11, 4, 1, "#fff4e2");
    g.box(x + 1, Y + 12, z + 10, 11, 5, 1, "#2d2a3a");
    g.box(x + 2, Y + 5, z + 10, 9, 6, 1, "#f7f2e6");
    for (const b of [6, 8]) g.box(x + 3, Y + b, z + 11, 7, 1, 1, "#8b8794");
    g.box(x + 3, Y + 13, z + 10, 7, 3, 1, "#fdf6df");
  });
  const leaf = WIN ? ["#2b5e4a", "#3a7a57", "#4f9567", "#7db78a"] : P.LEAF;
  const tree = (tx, tz, r, pal) => O(tz, () => P.tree(g, X(tx), Y, Z(tz) - 6, 13, r, pal));
  tree(3, 10, 15, leaf);
  tree(6, 14, 14, leaf);
  tree(21, 14, 15, leaf);
  const bush = (tx, tz) =>
    O(tz + 1, () => {
      g.next();
      P.blob(g, X(tx + 0.5), Y + 4, Z(tz + 0.5) + 1, 7.5, 7, 6.5, leaf, 0.2);
      if (!WIN)
        for (let i = 0; i < 9; i++) {
          const a = i * 2.4,
            q = 5 * hash(i, tx, tz);
          g.set(X(tx + 0.5) + Math.cos(a) * q * 1.1, Y + 10 - q * 0.6, Z(tz + 0.5) + 2 + Math.sin(a) * q, ["#ff8fb0", "#ffffff"][i % 2]);
        }
    });
  bush(21, 6);
  bush(14, 7);
  bush(9, 8);
  bush(8, 13);
  O(11, () => {
    P.rock(g, X(7.5) - 1, Y, Z(10.5) + 1, 7);
    P.rock(g, X(7.5) + 6, Y, Z(10.5) + 4, 4);
  });
  // buiten het hek, alleen te zien op brede schermen
  O(0, () => {
    for (const [x, z, q] of [
      [-2.6, 4.4, 15],
      [-4.4, 11, 14],
      [26.4, 6.5, 15],
      [28.2, 13, 14],
    ])
      P.tree(g, X(x), Y, Z(z) - 6, 13, q, leaf);
    for (const [x, z] of [
      [-1.9, 8.3],
      [-3.9, 14.6],
      [25.9, 10.6],
      [28.6, 2.6],
    ]) {
      g.next();
      P.blob(g, X(x), Y + 4, Z(z), 7.5, 7, 6.5, leaf, 0.2);
    }
  });
  if (WIN)
    O(4, () => {
      P.pine(g, X(21.5), Y, Z(4) - 6, 38, 11, ["#1f5a43", "#2a7052", "#3b8a62", "#5aa57a"], true);
      g.next();
      g.box(X(21.5) - 1, Y + 40, Z(4) - 7, 3, 3, 3, "#ffd34d", 70, 0);
      g.box(X(21.5) - 7, Y, Z(4), 4, 4, 4, "#d94a3d");
      g.box(X(21.5) + 3, Y, Z(4) + 1, 5, 3, 4, "#4a86d8");
    });
  snow(2, g.obj);
  // steiger
  {
    const o = g.obj;
    g.obj = 1;
    for (let i = 0; i < 14; i++) g.box(X(14.4) + i, Y, Z(12.8), 1, 1, 9, i % 4 === 3 ? "#8d5a34" : "#bd8752");
    g.obj = o;
  }
  const img = render(g, {
    w: W,
    h: H,
    cam: camera([X(12), Y, Z(8)]),
    sun: { dir: [-0.5, 0.85, 0.42], color: WIN ? "#fff0dc" : "#fff1cf", i: WIN ? 1 : 1.38 },
    sky: WIN ? "#a8c4f5" : "#a9ccff",
    skyI: WIN ? 0.8 : 0.9,
    ground: "#8a7a5a",
    groundI: 0.35,
    ao: 40,
  });
  // losse laag met alleen de voorwerpen, om over Balto heen te tekenen als hij erachter loopt
  const top = { w: W, h: H, data: Buffer.from(img.data) },
    R = objs.map((o) => ({ ...o, x0: 1e9, y0: 1e9, x1: 0, y1: 0 }));
  for (let i = 0; i < W * H; i++) {
    const id = img.ob[i],
      o = R.find((q) => q.z && id >= q.a && id <= q.b);
    if (!o) {
      top.data.fill(0, i * 4, i * 4 + 4);
      continue;
    }
    const x = i % W,
      y = (i / W) | 0;
    o.x0 = Math.min(o.x0, x);
    o.y0 = Math.min(o.y0, y);
    o.x1 = Math.max(o.x1, x + 1);
    o.y1 = Math.max(o.y1, y + 1);
  }
  // de hoekpalen staan boven en onder: alleen de onderste kunnen voor Balto staan
  const p = R.find((o) => o.z === 15.7);
  p.y0 = p.y1 - 52;
  // randen lossen in blokjes op in de achtergrondkleur
  const BAY = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const d = Math.min(x, y, W - 1 - x, H - 1 - y);
      if (d < FADE && (d / FADE) * 16 < BAY[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] + 0.5) img.data[(y * W + x) * 4 + 3] = 0;
    }
  return { img, top, objects: R.filter((o) => o.z && o.x1).map((o) => ({ z: o.z, x: o.x0, y: o.y0, w: o.x1 - o.x0, h: o.y1 - o.y0 })) };
}

function camera(target) {
  const k = 0.75,
    L = Math.hypot(1, k);
  return {
    dir: [0, -1 / L, -k / L],
    axes: [
      [1, 0, 0],
      [0, 0, -1],
    ],
    scale: 2,
    target,
  };
}

// Vier standen van de streep, zodat de bal kan rollen
function ball() {
  const size = 16;
  const radius = 6.6;
  const img = { w: size * 4, h: size, data: Buffer.alloc(size * 4 * size * 4) };
  const paint = (x, y, color) => {
    const at = (y * img.w + x) * 4;
    img.data.writeUInt32BE(((parseInt(color.slice(1), 16) << 8) | 255) >>> 0, at);
  };
  for (let frame = 0; frame < 4; frame++) {
    const turn = (frame * Math.PI) / 4 + 0.3;
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const dx = x + 0.5 - size / 2;
        const dy = y + 0.5 - (size - radius - 0.4);
        const r = Math.hypot(dx, dy);
        if (r > radius) continue;
        const light = (-dx * 0.6 - dy) / radius;
        const stripe = Math.abs(dx * Math.sin(turn) + dy * Math.cos(turn)) < 1.5;
        const tones = stripe ? ["#c9bfc4", "#efe6dc", "#ffffff"] : ["#a82a38", "#e2453c", "#ff7a63"];
        const edge = r > radius - 1;
        paint(frame * size + x, y, edge ? "#5c1522" : tones[light < -0.35 ? 0 : light < 0.55 ? 1 : 2]);
      }
    }
  }
  return img;
}

// minder kleurtinten, dus een kleiner bestand; met het oog niet te zien
const slim = (img) => {
  for (let i = 0; i < img.data.length; i++) if (i % 4 < 3) img.data[i] = Math.min(255, Math.round(img.data[i] / 8) * 8);
  return img;
};

const objects = {};
for (const [season, suffix] of [
  ["summer", ""],
  ["christmas", "_christmas"],
]) {
  const r = garden(season === "christmas");
  png(here(`${OUT}garden${suffix}.png`), slim(r.img));
  png(here(`${OUT}garden${suffix}_top.png`), slim(r.top));
  objects[season] = r.objects;
  console.log(`garden${suffix}.png`);
}
png(here(`${OUT}ball.png`), ball());
fs.writeFileSync(
  here("../../lib/garden.json"),
  JSON.stringify(
    { width: W, height: H, tile: TILE, left: (W - 24 * TILE) / 2, top: (H - 16 * TILE) / 2, columns: 24, rows: 16, objects },
    null,
    2,
  ) + "\n",
);
