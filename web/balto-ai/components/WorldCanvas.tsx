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

type Scene = { map: TiledMap; background: HTMLCanvasElement; dog: HTMLImageElement; ball: HTMLImageElement };

function loadImage(src: string) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Could not load ${src}`));
    img.src = src;
  });
}

function drawBackground(map: TiledMap, tiles: HTMLImageElement) {
  const canvas = document.createElement("canvas");
  canvas.width = map.width * TILE;
  canvas.height = map.height * TILE;
  const ctx = canvas.getContext("2d")!;
  const { firstgid, columns } = map.tilesets[0];

  for (const layer of map.layers) {
    if (layer.type !== "tilelayer" || !layer.visible || !layer.data) continue;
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
  if (lines.length > 3) {
    lines.length = 3;
    lines[2] = `${lines[2].slice(0, -1)}…`;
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

export default function WorldCanvas({ className = "" }: { className?: string }) {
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
    ])
      .then(([map, tiles, dog, ball]) => {
        if (!cancelled) setScene({ map, background: drawBackground(map, tiles), dog, ball });
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!scene || !canvas) return;
    const ctx = canvas.getContext("2d")!;
    const { map, background, dog, ball } = scene;
    canvas.width = map.width * TILE * SCALE;
    canvas.height = map.height * TILE * SCALE;

    const walk = { points: [] as Point[], start: 0, toX: -1, toY: -1 };
    const roll = { fromX: -1, fromY: -1, toX: -1, toY: -1, start: 0, duration: 1 };

    const drawBall = (x: number, y: number, frame: number) => {
      ctx.drawImage(ball, frame * BALL, 0, BALL, BALL, x * SCALE, y * SCALE, BALL * SCALE, BALL * SCALE);
    };
    let frameId = 0;

    const render = (now: number) => {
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
      ctx.drawImage(background, 0, 0, canvas.width, canvas.height);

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
        ctx.restore();
        if (frontBall) drawBall(frontBall.x, frontBall.y, frontBall.frame);

        const centerX = screenX + (DOG_W * SCALE) / 2;
        const icon = world.celebrating
          ? "✨"
          : (brain?.active && THOUGHTS[brain.active]) || POSE_ICONS[pose] || (brain?.want ? "🎯" : undefined);
        if (world.speech) {
          bubble(ctx, world.speech, centerX, screenY, 260);
        } else if (icon) {
          ctx.font = "26px ui-sans-serif, system-ui, sans-serif";
          ctx.textBaseline = "bottom";
          ctx.fillText(icon, centerX + 10, screenY + 4 + Math.sin(now / 300) * 3);
        }
      }

      const dark = 0.45 * (1 - daylight(sim)) ** 2;
      if (dark > 0.01) {
        ctx.fillStyle = `rgba(16, 24, 72, ${dark})`;
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }

      frameId = requestAnimationFrame(render);
    };

    frameId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(frameId);
  }, [scene]);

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
