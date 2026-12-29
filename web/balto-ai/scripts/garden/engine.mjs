// Klein voxel-raster met een ray-caster: zon, schaduw en omgevingslicht in pixelart-stappen.
import fs from "node:fs";
import zlib from "node:zlib";
export const hash = (x, y, z) => {
  let h = (x * 374761393 + y * 668265263 + z * 1274126177) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
const vn = (x, z, s) => {
  const X = x / s,
    Z = z / s,
    i = Math.floor(X),
    j = Math.floor(Z),
    f = X - i,
    g = Z - j,
    u = f * f * (3 - 2 * f),
    v = g * g * (3 - 2 * g);
  const a = hash(i, 7, j),
    b = hash(i + 1, 7, j),
    c = hash(i, 7, j + 1),
    d = hash(i + 1, 7, j + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
};
export const noise = (x, z, s) => vn(x, z, s) * 0.65 + vn(x + 91, z + 17, s / 2) * 0.35;
export const hex = (h) => parseInt(h.slice(1), 16);
export class Grid {
  constructor(nx, ny, nz) {
    Object.assign(this, { nx, ny, nz });
    const n = nx * ny * nz;
    this.c = new Uint32Array(n);
    this.o = new Uint8Array(n);
    this.e = new Uint8Array(n);
    this.obj = 1;
    this.j = 0.1;
  }
  i(x, y, z) {
    return x + this.nx * (z + this.nz * y);
  }
  in(x, y, z) {
    return x >= 0 && y >= 0 && z >= 0 && x < this.nx && y < this.ny && z < this.nz;
  }
  next() {
    this.obj = (this.obj % 254) + 1;
    return this;
  }
  set(x, y, z, col, em = 0, j = this.j) {
    x |= 0;
    y |= 0;
    z |= 0;
    if (!this.in(x, y, z)) return;
    if (typeof col === "string") col = hex(col);
    const k = 1 + (Math.floor(hash(x, y, z) * 4) / 3 - 0.5) * j;
    const f = (v) => Math.min(255, Math.round(v * k));
    const i = this.i(x, y, z);
    this.c[i] = (0xff000000 | (f((col >> 16) & 255) << 16) | (f((col >> 8) & 255) << 8) | f(col & 255)) >>> 0;
    this.o[i] = this.obj;
    this.e[i] = em;
  }
  del(x, y, z, w = 1, h = 1, d = 1) {
    for (let a = 0; a < w; a++)
      for (let b = 0; b < h; b++) for (let c = 0; c < d; c++) if (this.in(x + a, y + b, z + c)) this.c[this.i(x + a, y + b, z + c)] = 0;
  }
  box(x, y, z, w, h, d, col, em = 0, j) {
    for (let b = 0; b < h; b++) for (let c = 0; c < d; c++) for (let a = 0; a < w; a++) this.set(x + a, y + b, z + c, col, em, j);
  }
  cyl(cx, y, cz, r, h, col, em = 0, j) {
    for (let b = 0; b < h; b++)
      for (let z = Math.floor(cz - r); z <= cz + r; z++)
        for (let x = Math.floor(cx - r); x <= cx + r; x++)
          if ((x + 0.5 - cx) ** 2 + (z + 0.5 - cz) ** 2 <= r * r) this.set(x, y + b, z, col, em, j);
  }
}
const lin = new Float32Array(256).map((_, i) => (i / 255) ** 2.2);
const norm = (v) => {
  const l = Math.hypot(...v);
  return v.map((a) => a / l);
};
const L3 = (h) => {
  const c = typeof h === "string" ? hex(h) : h;
  return [lin[(c >> 16) & 255], lin[(c >> 8) & 255], lin[c & 255]];
};
const BAY = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => v / 16 - 0.47);
export function render(g, o) {
  const {
    w,
    h,
    cam,
    sun,
    sky = "#9db8e8",
    skyI = 0.7,
    ground = "#7a6a50",
    groundI = 0.25,
    ao = 32,
    aoR = 26,
    bands = 14,
    edge = 0.55,
    hi = 1.16,
  } = o;
  const { nx, ny, nz } = g,
    C = g.c;
  let T = 0,
    AX = 0,
    IDX = -1;
  const trace = (ox, oy, oz, dx, dy, dz, maxT) => {
    let t0 = 0,
      t1 = maxT,
      ax = 1;
    for (let a = 0; a < 3; a++) {
      const O = a == 0 ? ox : a == 1 ? oy : oz,
        D = a == 0 ? dx : a == 1 ? dy : dz,
        N = a == 0 ? nx : a == 1 ? ny : nz;
      if (Math.abs(D) < 1e-9) {
        if (O < 0 || O >= N) return false;
      } else {
        let p = -O / D,
          q = (N - O) / D;
        if (p > q) {
          const s = p;
          p = q;
          q = s;
        }
        if (p > t0) {
          t0 = p;
          ax = a;
        }
        if (q < t1) t1 = q;
      }
    }
    if (t0 >= t1) return false;
    const e = t0 + 1e-4;
    let x = Math.floor(ox + dx * e),
      y = Math.floor(oy + dy * e),
      z = Math.floor(oz + dz * e);
    x = x < 0 ? 0 : x >= nx ? nx - 1 : x;
    y = y < 0 ? 0 : y >= ny ? ny - 1 : y;
    z = z < 0 ? 0 : z >= nz ? nz - 1 : z;
    const sx = dx > 0 ? 1 : -1,
      sy = dy > 0 ? 1 : -1,
      sz = dz > 0 ? 1 : -1;
    const ix = Math.abs(1 / dx),
      iy = Math.abs(1 / dy),
      iz = Math.abs(1 / dz);
    let tx = dx ? (x + (dx > 0 ? 1 : 0) - ox) / dx : 1e9,
      ty = dy ? (y + (dy > 0 ? 1 : 0) - oy) / dy : 1e9,
      tz = dz ? (z + (dz > 0 ? 1 : 0) - oz) / dz : 1e9,
      t = t0;
    for (;;) {
      const i = x + nx * (z + nz * y);
      if (C[i]) {
        T = t;
        AX = ax;
        IDX = i;
        return true;
      }
      if (tx < ty && tx < tz) {
        x += sx;
        t = tx;
        tx += ix;
        ax = 0;
        if (x < 0 || x >= nx) return false;
      } else if (ty < tz) {
        y += sy;
        t = ty;
        ty += iy;
        ax = 1;
        if (y < 0 || y >= ny) return false;
      } else {
        z += sz;
        t = tz;
        tz += iz;
        ax = 2;
        if (z < 0 || z >= nz) return false;
      }
      if (t > t1) return false;
    }
  };
  const f = norm(cam.dir),
    [r, u] = cam.axes;
  const S = sun ? norm(sun.dir) : null,
    SC = sun ? L3(sun.color).map((v) => v * sun.i) : null,
    K = L3(sky).map((v) => v * skyI),
    G = L3(ground).map((v) => v * groundI);
  const dirs = [];
  for (let i = 0; i < ao; i++) {
    const q = (i + 0.5) / ao,
      p = i * 2.399963;
    const s = Math.sqrt(q);
    dirs.push([s * Math.cos(p), s * Math.sin(p), Math.sqrt(1 - q)]);
  }
  const N = w * h,
    col = new Float32Array(N * 3),
    dep = new Float32Array(N).fill(1e9),
    ob = new Uint8Array(N),
    nm = new Uint8Array(N),
    em = new Uint8Array(N),
    A = new Uint8Array(N);
  for (let py = 0; py < h; py++)
    for (let px = 0; px < w; px++) {
      const k = py * w + px,
        X = px + 0.5 - w / 2,
        Y = h / 2 - py - 0.5;
      const D = f,
        O = [0, 1, 2].map((a) => cam.target[a] + (r[a] * X + u[a] * Y) / cam.scale - f[a] * 600);
      if (!trace(O[0], O[1], O[2], D[0], D[1], D[2], 2000)) continue;
      const t = T,
        ax = AX,
        id = IDX,
        c = C[id],
        s = D[ax] > 0 ? -1 : 1,
        n = [0, 0, 0];
      n[ax] = s;
      const P = [0, 1, 2].map((a) => O[a] + D[a] * t + n[a] * 0.01);
      dep[k] = t;
      ob[k] = g.o[id];
      nm[k] = ax * 2 + (s > 0 ? 1 : 0);
      A[k] = 1;
      em[k] = g.e[id];
      let R = 0,
        Gg = 0,
        B = 0;
      if (g.e[id]) {
        const e = g.e[id] / 40;
        R = Gg = B = e;
      } else {
        const a1 = (ax + 1) % 3,
          a2 = (ax + 2) % 3;
        let vis = 0,
          up = 0;
        for (const d of dirs) {
          const v = [0, 0, 0];
          v[ax] = d[2] * s;
          v[a1] = d[0];
          v[a2] = d[1];
          if (!trace(P[0], P[1], P[2], v[0], v[1], v[2], aoR)) {
            vis++;
            up += v[1] * 0.5 + 0.5;
          }
        }
        up /= ao;
        vis /= ao;
        const dn = vis - up;
        R = K[0] * up + G[0] * dn;
        Gg = K[1] * up + G[1] * dn;
        B = K[2] * up + G[2] * dn;
        if (S) {
          const nl = S[ax] * s;
          if (nl > 0 && !trace(P[0], P[1], P[2], S[0], S[1], S[2], 900)) {
            R += SC[0] * nl;
            Gg += SC[1] * nl;
            B += SC[2] * nl;
          }
        }
        if (bands) {
          const lum = Math.max(R, Gg, B, 1e-4),
            q = Math.max(0.35, Math.round(Math.sqrt(lum) * bands + BAY[(py & 3) * 4 + (px & 3)] * 0.9)) / bands;
          const m = (q * q) / lum;
          R *= m;
          Gg *= m;
          B *= m;
        }
      }
      R *= lin[(c >> 16) & 255];
      Gg *= lin[(c >> 8) & 255];
      B *= lin[c & 255];
      col[k * 3] = R;
      col[k * 3 + 1] = Gg;
      col[k * 3 + 2] = B;
    }
  const out = Buffer.alloc(N * 4);
  for (let py = 0; py < h; py++)
    for (let px = 0; px < w; px++) {
      const k = py * w + px;
      if (!A[k]) continue;
      let m = 1;
      if (!em[k]) {
        let sil = false,
          top = false;
        for (const [a, b] of [
          [1, 0],
          [-1, 0],
          [0, 1],
          [0, -1],
        ]) {
          const x = px + a,
            y = py + b;
          if (x < 0 || y < 0 || x >= w || y >= h) continue;
          const q = y * w + x;
          if (ob[q] !== ob[k] && dep[q] > dep[k] + 1.2) sil = true;
          if (A[q] && ob[q] === ob[k] && nm[k] === 3 && nm[q] !== 3 && b === 1 && Math.abs(dep[q] - dep[k]) < 4) top = true;
        }
        if (sil) m = edge;
        else if (top) m = hi;
      }
      for (let a = 0; a < 3; a++) {
        let v = col[k * 3 + a] * m;
        v = v > 0.75 ? 0.75 + (1 - Math.exp(-(v - 0.75) * 2)) * 0.25 : v;
        out[k * 4 + a] = Math.max(0, Math.min(255, Math.round(v ** (1 / 2.2) * 255)));
      }
      out[k * 4 + 3] = 255;
    }
  return { w, h, data: out, ob };
}
const crcT = new Uint32Array(256).map((_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
  return n >>> 0;
});
const crc = (b) => {
  let c = ~0 >>> 0;
  for (const v of b) c = crcT[(c ^ v) & 255] ^ (c >>> 8);
  return ~c >>> 0;
};
export function png(path, { w, h, data }) {
  const ch = (t, d) => {
    const b = Buffer.concat([Buffer.from(t), d]),
      l = Buffer.alloc(4),
      c = Buffer.alloc(4);
    l.writeUInt32BE(d.length);
    c.writeUInt32BE(crc(b));
    return Buffer.concat([l, b, c]);
  };
  const H = Buffer.alloc(13);
  H.writeUInt32BE(w);
  H.writeUInt32BE(h, 4);
  H[8] = 8;
  H[9] = 6;
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) data.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4);
  fs.writeFileSync(
    path,
    Buffer.concat([
      Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
      ch("IHDR", H),
      ch("IDAT", zlib.deflateSync(raw, { level: 9 })),
      ch("IEND", Buffer.alloc(0)),
    ]),
  );
}
