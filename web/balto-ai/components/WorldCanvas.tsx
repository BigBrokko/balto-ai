"use client";

import { useEffect, useRef, useState } from "react";
import { useSimulation, type SimState } from "@/components/SimulationProvider";

const TILE = 16;
const SCALE = 3;
const DOG_W = 32;
const DOG_H = 20;
const DOG_HEADROOM = 4;
const BALL = 8;
const MS_PER_TILE = 300;
const ROLL_MS_PER_TILE = 150;
const HAT_PAD = 8;
const HAT_H = DOG_H + HAT_PAD;
const TREE_TILE = { x: 21, y: 3 };
const LIGHT_COLORS = ["#ff4d4d", "#ffd23f", "#4dd06a", "#4da6ff"];
const LIGHT_SPACING = 12;
const LIGHT_Y = 7;
const HALO = 6 * SCALE;
const FRAME_MS = 1000 / 30;

const ANIMATIONS: Record<string, { frames: number[]; fps: number }> = {
  idle: { frames: [0, 1], fps: 2 },
  walk: { frames: [2, 3, 4, 5], fps: 10 },
  sleep: { frames: [6, 7], fps: 1 },
  eat: { frames: [8, 9], fps: 4 },
  read: { frames: [10, 11], fps: 2 },
  play: { frames: [12, 13, 14, 13], fps: 6 },
};

const THOUGHTS: Record<string, string> = {
  decision: "💭",
  writer: "✏️",
  knowledge: "💡",
  people: "👋",
  wants: "🎯",
};

const POSE_ICONS: Record<string, string> = { sleep: "💤" };

type TiledLayer = { name: string; type: string; visible: boolean; data?: number[] };
type TiledMap = {
  width: number;
  height: number;
  layers: TiledLayer[];
  tilesets: { firstgid: number; columns: number }[];
};

type Point = { x: number; y: number };

function along(points: Point[], distance: number) {
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1];
    const b = points[i];
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    if (distance < length) {
      const t = distance / length;
      return { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, dx: b.x - a.x, done: false };
    }
    distance -= length;
  }
  const last = points[points.length - 1];
  return { x: last.x, y: last.y, dx: 0, done: true };
}

type Scene = {
  map: TiledMap;
  background: HTMLCanvasElement;
  dog: HTMLImageElement;
  ball: HTMLImageElement;
  hat?: HTMLImageElement;
  tree?: HTMLImageElement;
};

function loadImage(src: string) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Could not load ${src}`));
    img.src = src;
  });
}

function drawLayers(map: TiledMap, tiles: HTMLImageElement, include: (layer: TiledLayer) => boolean) {
  const canvas = document.createElement("canvas");
  canvas.width = map.width * TILE;
  canvas.height = map.height * TILE;
  const ctx = canvas.getContext("2d")!;
  const { firstgid, columns } = map.tilesets[0];

  for (const layer of map.layers) {
    if (layer.type !== "tilelayer" || !layer.visible || !layer.data || !include(layer)) continue;
    layer.data.forEach((gid, i) => {
      if (!gid) return;
      const index = gid - firstgid;
      ctx.drawImage(
        tiles,
        (index % columns) * TILE,
        Math.floor(index / columns) * TILE,
        TILE,
        TILE,
        (i % map.width) * TILE,
        Math.floor(i / map.width) * TILE,
        TILE,
        TILE,
      );
    });
  }
  return canvas;
}

function snowCover(canvas: HTMLCanvasElement, map: TiledMap, tiles: HTMLImageElement) {
  const { width: w, height: h } = canvas;
  const decor = drawLayers(map, tiles, (layer) => layer.name === "decor").getContext("2d")!.getImageData(0, 0, w, h).data;
  const ctx = canvas.getContext("2d")!;
  const image = ctx.getImageData(0, 0, w, h);
  const out = image.data;
  const solid = (x: number, y: number) => y >= 0 && y < h && decor[(y * w + x) * 4 + 3] > 0;
  const paint = (x: number, y: number, [r, g, b]: number[]) => {
    const i = (y * w + x) * 4;
    out[i] = r;
    out[i + 1] = g;
    out[i + 2] = b;
  };

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (solid(x, y)) continue;
      const i = (y * w + x) * 4;
      for (let c = 0; c < 3; c++) out[i + c] = Math.round(out[i + c] * 0.8 + 255 * 0.2);
    }
  }

  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let n = 0; n < (w * h) / 30; n++) {
    const x = Math.floor(random() * w);
    const y = Math.floor(random() * h);
    if (solid(x, y)) continue;
    paint(x, y, [240, 246, 252]);
    if (random() < 0.3 && x + 1 < w && !solid(x + 1, y)) paint(x + 1, y, [226, 236, 246]);
  }

  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      if (!solid(x, y) || solid(x, y - 1)) continue;
      paint(x, y, [244, 249, 255]);
      if (solid(x, y + 1)) paint(x, y + 1, [214, 228, 240]);
    }
  }
  ctx.putImageData(image, 0, 0);
}

function drawBackground(map: TiledMap, tiles: HTMLImageElement, snowy: boolean) {
  const canvas = drawLayers(map, tiles, () => true);
  if (snowy) snowCover(canvas, map, tiles);
  return canvas;
}

type Lights = { wire: Path2D; halos: HTMLCanvasElement[] };

function prepareLights(map: TiledMap): Lights {
  const wire = new Path2D();
  for (let x = TILE; x <= (map.width - 1) * TILE; x += 2) {
    const sag = Math.sin(((x - TILE) / (LIGHT_SPACING * 2)) * Math.PI) ** 2 * 3;
    if (x === TILE) wire.moveTo(x * SCALE, (LIGHT_Y + sag - 2) * SCALE);
    else wire.lineTo(x * SCALE, (LIGHT_Y + sag - 2) * SCALE);
  }
  const halos = LIGHT_COLORS.map((color) => {
    const halo = document.createElement("canvas");
    halo.width = halo.height = HALO * 2;
    const ctx = halo.getContext("2d")!;
    const gradient = ctx.createRadialGradient(HALO, HALO, 0, HALO, HALO, HALO);
    gradient.addColorStop(0, `${color}aa`);
    gradient.addColorStop(1, `${color}00`);
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, HALO * 2, HALO * 2);
    return halo;
  });
  return { wire, halos };
}

function drawLights(ctx: CanvasRenderingContext2D, map: TiledMap, lights: Lights, now: number, glow: number) {
  const y = LIGHT_Y * SCALE;
  ctx.strokeStyle = "#1d2b1d";
  ctx.lineWidth = SCALE;
  ctx.stroke(lights.wire);

  ctx.globalAlpha = glow;
  for (let i = 0, x = TILE + LIGHT_SPACING; x < (map.width - 1) * TILE; i++, x += LIGHT_SPACING * 2) {
    if (Math.floor(now / 700 + i) % 3 !== 0) ctx.drawImage(lights.halos[i % LIGHT_COLORS.length], x * SCALE - HALO, y + 2 * SCALE - HALO);
  }
  ctx.globalAlpha = 1;
  for (let i = 0, x = TILE + LIGHT_SPACING; x < (map.width - 1) * TILE; i++, x += LIGHT_SPACING * 2) {
    const on = Math.floor(now / 700 + i) % 3 !== 0;
    ctx.fillStyle = on ? LIGHT_COLORS[i % LIGHT_COLORS.length] : "#3a3a3a";
    ctx.fillRect(x * SCALE - SCALE, y + SCALE, 2 * SCALE, 3 * SCALE);
  }
}

function daylight(state: SimState | null) {
  if (!state?.ticks_in_day) return 1;
  const fraction = state.tick / state.ticks_in_day;
  return 0.5 - 0.5 * Math.cos(2 * Math.PI * fraction);
}

export function clock(state: SimState | null) {
  if (!state?.ticks_in_day) return "";
  const minutes = Math.floor((state.tick / state.ticks_in_day) * 24 * 60);
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

function bubble(ctx: CanvasRenderingContext2D, text: string, centerX: number, bottomY: number, maxWidth: number) {
  ctx.font = "bold 15px ui-sans-serif, system-ui, sans-serif";
  const words = text.split(" ");
  const lines: string[] = [];
  let line = "";
  for (const word of words) {
    const next = line ? `${line} ${word}` : word;
    if (ctx.measureText(next).width > maxWidth && line) {
      lines.push(line);
      line = word;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  if (lines.length > 4) {
    lines.length = 4;
    lines[3] = `${lines[3].slice(0, -1)}…`;
  }

  const padding = 8;
  const lineHeight = 19;
  const width = Math.max(...lines.map((l) => ctx.measureText(l).width)) + padding * 2;
  const height = lines.length * lineHeight + padding * 2 - 4;
  const x = Math.min(Math.max(centerX - width / 2, 4), ctx.canvas.width - width - 4);
  const y = Math.max(bottomY - height - 10, 4);

  ctx.fillStyle = "#fff";
  ctx.strokeStyle = "#000";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.roundRect(x, y, width, height, 6);
  ctx.moveTo(centerX - 7, y + height);
  ctx.lineTo(centerX, y + height + 9);
  ctx.lineTo(centerX + 7, y + height);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#fff";
  ctx.fillRect(centerX - 6, y + height - 3, 12, 5);

  ctx.fillStyle = "#000";
  ctx.textBaseline = "top";
  lines.forEach((l, i) => ctx.fillText(l, x + padding, y + padding + i * lineHeight));
}

export default function WorldCanvas({ className = "", christmas = false }: { className?: string; christmas?: boolean }) {
  const { state } = useSimulation();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const stateRef = useRef<SimState | null>(null);
  const [scene, setScene] = useState<Scene | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    stateRef.current = state;
  }, [state]);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      fetch("/api/world", { cache: "no-store" }).then((r) => {
        if (!r.ok) throw new Error("Could not load the map");
        return r.json() as Promise<TiledMap>;
      }),
      loadImage("/api/world/tiles"),
      loadImage("/world/balto.png"),
      loadImage("/world/ball.png"),
      christmas ? loadImage("/world/balto_hat.png") : undefined,
      christmas ? loadImage("/world/xmas_tree.png") : undefined,
    ])
      .then(([map, tiles, dog, ball, hat, tree]) => {
        if (!cancelled) setScene({ map, background: drawBackground(map, tiles, christmas), dog, ball, hat, tree });
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, [christmas]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!scene || !canvas) return;
    const ctx = canvas.getContext("2d")!;
    const { map, background, dog, ball, hat, tree } = scene;
    const drawTree = () => {
      if (!tree) return;
      const left = (TREE_TILE.x * TILE + TILE / 2 - tree.width / 2) * SCALE;
      const top = ((TREE_TILE.y + 1) * TILE - tree.height) * SCALE;
      ctx.drawImage(tree, left, top, tree.width * SCALE, tree.height * SCALE);
    };
    canvas.width = map.width * TILE * SCALE;
    canvas.height = map.height * TILE * SCALE;
    const scaled = document.createElement("canvas");
    scaled.width = canvas.width;
    scaled.height = canvas.height;
    const scaledCtx = scaled.getContext("2d")!;
    scaledCtx.imageSmoothingEnabled = false;
    scaledCtx.drawImage(background, 0, 0, canvas.width, canvas.height);
    const lights = christmas ? prepareLights(map) : null;

    const walk = { points: [] as Point[], start: 0, toX: -1, toY: -1 };
    const roll = { fromX: -1, fromY: -1, toX: -1, toY: -1, start: 0, duration: 1 };

    const drawBall = (x: number, y: number, frame: number) => {
      ctx.drawImage(ball, frame * BALL, 0, BALL, BALL, x * SCALE, y * SCALE, BALL * SCALE, BALL * SCALE);
    };
    let frameId = 0;
    let lastFrame = 0;

    const render = (now: number) => {
      frameId = requestAnimationFrame(render);
      if (now - lastFrame < FRAME_MS - 2) return;
      lastFrame = now;
      const sim = stateRef.current;
      const brain = sim?.brain;
      const world = brain?.world;

      if (world && (world.x !== walk.toX || world.y !== walk.toY)) {
        const target = { x: world.x, y: world.y };
        if (walk.points.length) {
          const here = along(walk.points, (now - walk.start) / MS_PER_TILE);
          const steps = (world.steps ?? []).map(([x, y]) => ({ x, y }));
          walk.points = [{ x: here.x, y: here.y }, ...steps, target];
        } else {
          walk.points = [target];
        }
        walk.toX = world.x;
        walk.toY = world.y;
        walk.start = now;
      }

      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(scaled, 0, 0);
      const dogBehindTree = !!world && world.y < TREE_TILE.y;
      if (!dogBehindTree) drawTree();

      if (world) {
        const spot = along(walk.points, (now - walk.start) / MS_PER_TILE);
        const { x, y } = spot;
        const moving = !spot.done;
        const facing = moving && spot.dx ? (spot.dx > 0 ? "right" : "left") : world.facing;
        const readingNow = brain?.active === "reader" && brain.decision?.action === "read_article";
        const pose = moving ? "walk" : readingNow ? "read" : world.pose;
        const animation = ANIMATIONS[pose] ?? ANIMATIONS.idle;
        const frame = animation.frames[Math.floor((now / 1000) * animation.fps) % animation.frames.length];

        let frontBall: { x: number; y: number; frame: number } | null = null;
        if (world.ball) {
          const restX = world.ball.x * TILE + (TILE - BALL) / 2;
          const restY = world.ball.y * TILE + TILE - BALL;
          let ballX: number;
          let ballY: number;
          let ballFrame = 0;
          let ballInFront: boolean;

          if (world.pose === "play" && moving && roll.toX >= 0) {
            ballX = roll.toX;
            ballY = roll.toY;
            ballInFront = false;
          } else if (pose === "play") {
            const front = x * TILE + TILE / 2 + (facing === "right" ? 13 : -13 - BALL);
            ballX = front;
            ballY = y * TILE + TILE - BALL - Math.abs(Math.sin(now / 160)) * 12;
            ballFrame = Math.floor(now / 120) % 2;
            Object.assign(roll, { fromX: ballX, fromY: y * TILE + TILE - BALL, toX: restX, toY: restY, start: now });
            roll.duration = Math.max(300, (Math.hypot(restX - ballX, restY - roll.fromY) / TILE) * ROLL_MS_PER_TILE);
            ballInFront = true;
          } else {
            if (roll.toX < 0) Object.assign(roll, { fromX: restX, fromY: restY, toX: restX, toY: restY, start: now });
            if (restX !== roll.toX || restY !== roll.toY) {
              Object.assign(roll, { fromX: roll.toX, fromY: roll.toY, toX: restX, toY: restY, start: now });
              roll.duration = Math.max(300, (Math.hypot(restX - roll.fromX, restY - roll.fromY) / TILE) * ROLL_MS_PER_TILE);
            }
            const t = Math.min(1, (now - roll.start) / roll.duration);
            const eased = 1 - (1 - t) ** 2;
            ballX = roll.fromX + (roll.toX - roll.fromX) * eased;
            ballY = roll.fromY + (roll.toY - roll.fromY) * eased;
            ballFrame = t < 1 ? Math.floor(now / 90) % 2 : 0;
            ballInFront = world.ball.y > y;
          }

          if (ballInFront) frontBall = { x: ballX, y: ballY, frame: ballFrame };
          else drawBall(ballX, ballY, ballFrame);
        }

        const screenX = (x * TILE + TILE / 2 - DOG_W / 2) * SCALE;
        const screenY = (y * TILE - DOG_HEADROOM) * SCALE;
        ctx.save();
        if (facing === "left") {
          ctx.translate(screenX + DOG_W * SCALE, screenY);
          ctx.scale(-1, 1);
        } else {
          ctx.translate(screenX, screenY);
        }
        ctx.drawImage(dog, frame * DOG_W, 0, DOG_W, DOG_H, 0, 0, DOG_W * SCALE, DOG_H * SCALE);
        if (hat) ctx.drawImage(hat, frame * DOG_W, 0, DOG_W, HAT_H, 0, -HAT_PAD * SCALE, DOG_W * SCALE, HAT_H * SCALE);
        ctx.restore();
        if (dogBehindTree) drawTree();
        if (frontBall) drawBall(frontBall.x, frontBall.y, frontBall.frame);

        const centerX = screenX + (DOG_W * SCALE) / 2;
        const headTop = screenY - (hat ? 6 * SCALE : 0);
        const icon = world.celebrating
          ? "✨"
          : (brain?.active && THOUGHTS[brain.active]) || POSE_ICONS[pose] || (brain?.want ? "🎯" : undefined);
        if (world.speech) {
          bubble(ctx, world.speech, centerX, headTop, 260);
        } else if (icon) {
          ctx.font = "26px ui-sans-serif, system-ui, sans-serif";
          ctx.textBaseline = "bottom";
          ctx.fillText(icon, centerX + 10, headTop + 4 + Math.sin(now / 300) * 3);
        }
      }

      const dark = 0.45 * (1 - daylight(sim)) ** 2;
      if (dark > 0.01) {
        ctx.fillStyle = `rgba(16, 24, 72, ${dark})`;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }
      if (lights) drawLights(ctx, map, lights, now, Math.min(1, 0.35 + dark * 2.5));
    };

    frameId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(frameId);
  }, [scene, christmas]);

  if (error) return <p className="p-4 text-sm text-red-600">{error}</p>;

  return (
    <canvas
      ref={canvasRef}
      className={className}
      style={{ imageRendering: "pixelated", aspectRatio: scene ? `${scene.map.width} / ${scene.map.height}` : "3 / 2" }}
      aria-label="Balto's garden"
    />
  );
}
