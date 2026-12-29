"use client";

import { useEffect, useRef, useState } from "react";
import { drawIcon, iconSize, type IconName } from "@/components/PixelIcon";
import { useSimulation, type SimState } from "@/components/SimulationProvider";
import { GARDEN, NIGHT } from "@/lib/garden";

const { tile: TILE, left: LEFT, top: TOP, width: WIDTH, height: HEIGHT, mapWidth: MAP_W, mapHeight: MAP_H } = GARDEN;

// Sprite van Balto: 10 beeldjes per rij, met zijn poten op ORIGIN
const DOG_W = 102;
const DOG_H = 72;
const ORIGIN_X = 51;
const ORIGIN_Y = 61;
const SHEET_COLUMNS = 10;
const BALL = 16;
const BALL_FRAMES = 4;
const NOSE = 35;

const MS_PER_TILE = 300;
const ROLL_MS_PER_TILE = 150;
const FRAME_MS = 1000 / 30;
const BUBBLE_MARGIN = 8;

const LIGHT_COLORS = ["#ff4d4d", "#ffd23f", "#35c26a", "#3f97ff"];
const LIGHT_SPACING = 14;
const HALO = 12;

type Animation = { frames: number; fps: number; head: number; cell?: { w: number; h: number; x: number; y: number } };

const ANIMATIONS = {
  sit: { frames: 69, fps: 12, head: 45 },
  stand: { frames: 30, fps: 24, head: 40 },
  walk: { frames: 15, fps: 24, head: 40 },
  sleep: { frames: 55, fps: 12, head: 24 },
  think: { frames: 69, fps: 12, head: 45 },
  talk: { frames: 120, fps: 24, head: 45 },
  listen: { frames: 60, fps: 12, head: 45 },
  eat: { frames: 15, fps: 12, head: 32 },
  read: { frames: 30, fps: 12, head: 40 },
  jump: { frames: 16, fps: 14, head: 54, cell: { w: 110, h: 96, x: 55, y: 85 } },
} satisfies Record<string, Animation>;
type AnimationName = keyof typeof ANIMATIONS;
const ANIMATION_NAMES = Object.keys(ANIMATIONS) as AnimationName[];
const HAT_HEIGHT = 14;

// Sprong per beeldje: door de poten, voorpoten op, afzetten met de achterpoten, landen op de voorpoten
const JUMP_LIFT = [0, 0, 0, 0, 0, 1, 8, 13, 15, 13, 7, 0, 0, 0, 0, 0];
const JUMP_UP = 3;
const JUMP_DOWN = 14;

// Balto kopt de bal bovenin zijn sprong. Daarna valt de bal en stuitert hij terug naar zijn neus.
const HIT = 7.5 / JUMP_LIFT.length;
const HIT_HEIGHT = 40;
const FALL = 0.62;
const BOUNCE = 1 - FALL;
const GRAVITY = (2 * HIT_HEIGHT) / BOUNCE ** 2;

function ballLift(jumps: number) {
  if (jumps < HIT - BOUNCE) return 0;
  const t = (jumps - HIT + 1) % 1;
  if (t >= FALL) return HIT_HEIGHT - (GRAVITY * (1 - t) ** 2) / 2;
  const speed = (GRAVITY * FALL) / 2 - HIT_HEIGHT / FALL;
  return HIT_HEIGHT + speed * t - (GRAVITY * t ** 2) / 2;
}

const POSES: Record<string, AnimationName> = {
  walk: "walk",
  sleep: "sleep",
  eat: "eat",
  read: "read",
  play: "jump",
};

const THOUGHTS: Record<string, IconName> = {
  decision: "thinking",
  writer: "writing",
  knowledge: "idea",
  people: "person",
  wants: "target",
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
  background: HTMLImageElement;
  objects: HTMLImageElement;
  ball: HTMLImageElement;
  dog: Record<AnimationName, HTMLImageElement>;
};

function loadImage(src: string) {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Could not load ${src}`));
    img.src = src;
  });
}

async function loadScene(christmas: boolean): Promise<Scene> {
  const garden = `/world/garden${christmas ? "_christmas" : ""}`;
  const [background, objects, ball, ...sheets] = await Promise.all([
    loadImage(`${garden}.png`),
    loadImage(`${garden}_top.png`),
    loadImage("/world/ball.png"),
    ...ANIMATION_NAMES.map((name) => loadImage(`/world/balto/${name}${christmas ? "_hat" : ""}.png`)),
  ]);
  const dog = Object.fromEntries(ANIMATION_NAMES.map((name, i) => [name, sheets[i]])) as Scene["dog"];
  return { background, objects, ball, dog };
}

function makeHalos() {
  return LIGHT_COLORS.map((color) => {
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
}

function drawLights(ctx: CanvasRenderingContext2D, halos: HTMLCanvasElement[], now: number, glow: number) {
  const start = LEFT + TILE;
  const end = LEFT + MAP_W - TILE;
  const sag = (x: number) => Math.round(TOP + 8 + Math.sin(((x - start) / (LIGHT_SPACING * 2)) * Math.PI) ** 2 * 5);

  ctx.fillStyle = "#26402f";
  for (let x = start; x < end; x++) ctx.fillRect(x, sag(x), 1, 1);
  for (let i = 0, x = start + LIGHT_SPACING / 2; x < end; i++, x += LIGHT_SPACING) {
    const on = Math.floor(now / 700 + i) % 3 !== 0;
    if (on) {
      ctx.globalAlpha = glow;
      ctx.drawImage(halos[i % halos.length], x - HALO, sag(x) + 2 - HALO);
      ctx.globalAlpha = 1;
    }
    ctx.fillStyle = on ? LIGHT_COLORS[i % LIGHT_COLORS.length] : "#46505f";
    ctx.fillRect(x - 1, sag(x) + 1, 3, 4);
  }
}

function daylight(state: SimState | null) {
  if (!state?.ticks_in_day) return 1;
  const fraction = state.tick / state.ticks_in_day;
  return 0.5 - 0.5 * Math.cos(2 * Math.PI * fraction);
}

export function darkness(state: SimState | null) {
  return 0.45 * (1 - daylight(state)) ** 2;
}

export function clock(state: SimState | null) {
  if (!state?.ticks_in_day) return "";
  const minutes = Math.floor((state.tick / state.ticks_in_day) * 24 * 60);
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

export default function WorldCanvas({ className = "", christmas = false }: { className?: string; christmas?: boolean }) {
  const { state } = useSimulation();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const bubbleRef = useRef<HTMLDivElement>(null);
  const stateRef = useRef<SimState | null>(null);
  const [scene, setScene] = useState<Scene | null>(null);
  const [error, setError] = useState<string | null>(null);
  const speech = state?.brain?.world?.speech;

  useEffect(() => {
    stateRef.current = state;
  }, [state]);

  useEffect(() => {
    let cancelled = false;
    loadScene(christmas)
      .then((loaded) => {
        if (!cancelled) setScene(loaded);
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
    ctx.imageSmoothingEnabled = false;
    const objects = GARDEN.objects[christmas ? "christmas" : "summer"];
    const halos = christmas ? makeHalos() : null;

    const walk = { points: [] as Point[], start: 0, toX: -1, toY: -1 };
    const roll = { fromX: -1, fromY: -1, toX: -1, toY: -1, start: 0, duration: 1, lift: 0 };
    let jumpStart: number | null = null;

    // Voorwerpen die dichterbij staan dan `row` komen voor Balto en de bal
    const drawInFrontOf = (row: number, x: number, y: number, w: number, h: number) => {
      for (const o of objects) {
        if (o.z <= row || o.x >= x + w || o.x + o.w <= x || o.y >= y + h || o.y + o.h <= y) continue;
        ctx.drawImage(scene.objects, o.x, o.y, o.w, o.h, o.x, o.y, o.w, o.h);
      }
    };

    const shadow = (x: number, y: number, half: number) => {
      ctx.fillStyle = christmas ? "rgba(52, 84, 150, 0.34)" : "rgba(16, 62, 44, 0.4)";
      ctx.fillRect(x - half, y - 1, half * 2, 3);
      ctx.fillRect(x - half + 3, y - 2, half * 2 - 6, 5);
    };

    // De bal rolt over de grond op (x, ground) en is `lift` pixels van de grond
    const drawBall = (x: number, ground: number, lift: number, frame: number) => {
      const px = Math.round(x);
      const py = Math.round(ground);
      shadow(px, py - 1, 7);
      const left = px - BALL / 2;
      const top = py - BALL - Math.round(lift);
      ctx.drawImage(scene.ball, (frame % BALL_FRAMES) * BALL, 0, BALL, BALL, left, top, BALL, BALL);
      drawInFrontOf((py - TOP) / TILE + 0.2, left, top, BALL, BALL);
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

      ctx.clearRect(0, 0, WIDTH, HEIGHT);
      ctx.drawImage(scene.background, 0, 0);

      if (world) {
        const spot = along(walk.points, (now - walk.start) / MS_PER_TILE);
        const moving = !spot.done;
        const facing = moving && spot.dx ? (spot.dx > 0 ? "right" : "left") : world.facing;
        const readingNow = brain?.active === "reader" && brain.decision?.action === "read_article";
        const pose = moving ? "walk" : readingNow ? "read" : world.pose;
        const thought = brain?.active ? THOUGHTS[brain.active] : undefined;

        let name = POSES[pose];
        if (!name) {
          if (world.celebrating) name = "jump";
          else if (world.speech) name = "talk";
          else if (thought) name = "think";
          else name = brain?.conversation_with ? "listen" : "sit";
        }

        // Een sprong begint altijd vooraan, en hij maakt hem af tot hij weer op vier poten staat
        const jumpFrame = jumpStart === null ? 0 : Math.floor(((now - jumpStart) / 1000) * ANIMATIONS.jump.fps) % ANIMATIONS.jump.frames;
        if (jumpFrame >= JUMP_UP && jumpFrame <= JUMP_DOWN) name = "jump";
        if (name !== "jump") jumpStart = null;
        else jumpStart ??= now;

        const { frames, fps, head, cell = { w: DOG_W, h: DOG_H, x: ORIGIN_X, y: ORIGIN_Y } }: Animation = ANIMATIONS[name];
        const elapsed = ((now - (jumpStart ?? 0)) / 1000) * fps;
        const frame = Math.floor(elapsed) % frames;
        const lift = name === "jump" ? JUMP_LIFT[frame] : 0;

        const dogX = Math.round(LEFT + (spot.x + 0.5) * TILE);
        const dogY = Math.round(TOP + (spot.y + 1) * TILE - 1);

        let frontBall: (() => void) | null = null;
        if (world.ball) {
          const restX = LEFT + (world.ball.x + 0.5) * TILE;
          const restY = TOP + (world.ball.y + 1) * TILE - 6;
          let draw: () => void;
          let inFront: boolean;

          if (world.pose === "play" && moving && roll.toX >= 0) {
            const { toX, toY } = roll;
            draw = () => drawBall(toX, toY, 0, 0);
            inFront = false;
          } else if (pose === "play") {
            const x = dogX + (facing === "right" ? NOSE : -NOSE);
            const height = ballLift(elapsed / frames);
            draw = () => drawBall(x, dogY, height, height ? Math.floor(now / 120) : 0);
            Object.assign(roll, { fromX: x, fromY: dogY, toX: restX, toY: restY, start: now, lift: height });
            roll.duration = Math.max(300, (Math.hypot(restX - x, restY - dogY) / TILE) * ROLL_MS_PER_TILE);
            inFront = true;
          } else {
            if (roll.toX < 0) Object.assign(roll, { fromX: restX, fromY: restY, toX: restX, toY: restY, start: now });
            const rolled = Math.min(1, (now - roll.start) / roll.duration);
            const eased = 1 - (1 - rolled) ** 2;
            const x = roll.fromX + (roll.toX - roll.fromX) * eased;
            const y = roll.fromY + (roll.toY - roll.fromY) * eased;
            const height = Math.max(0, roll.lift - ((now - roll.start) / 50) ** 2);
            const kicked = restX !== roll.toX || restY !== roll.toY;
            if (kicked) {
              Object.assign(roll, { fromX: x, fromY: y, toX: restX, toY: restY, start: now, lift: height });
              roll.duration = Math.max(300, (Math.hypot(restX - x, restY - y) / TILE) * ROLL_MS_PER_TILE);
            }
            draw = () => drawBall(x, y, height, kicked || rolled < 1 ? Math.floor(now / 70) : 0);
            inFront = y > dogY;
          }

          if (inFront) frontBall = draw;
          else draw();
        }

        shadow(dogX, dogY, 24 - Math.round(lift / 3));
        ctx.save();
        ctx.translate(dogX, dogY - lift);
        if (facing === "left") ctx.scale(-1, 1);
        ctx.drawImage(
          scene.dog[name],
          (frame % SHEET_COLUMNS) * cell.w,
          Math.floor(frame / SHEET_COLUMNS) * cell.h,
          cell.w,
          cell.h,
          -cell.x,
          -cell.y,
          cell.w,
          cell.h,
        );
        ctx.restore();
        drawInFrontOf(spot.y + 1.05, dogX - cell.x, dogY - lift - cell.y, cell.w, cell.h);
        frontBall?.();

        const headX = dogX + (facing === "right" ? 12 : -12);
        const headTop = dogY - head - (christmas ? HAT_HEIGHT : 0);
        const bubble = bubbleRef.current;
        if (bubble) {
          const scale = canvas.clientWidth / WIDTH;
          const mapWidth = MAP_W * scale;
          const x = (headX - LEFT) * scale;
          const width = bubble.offsetWidth;
          const left = Math.max(BUBBLE_MARGIN, Math.min(mapWidth - width - BUBBLE_MARGIN, x - width / 2));
          const top = Math.max(BUBBLE_MARGIN, (headTop - TOP) * scale - bubble.offsetHeight - 14);
          bubble.style.transform = `translate(${Math.round(left)}px, ${Math.round(top)}px)`;
          bubble.style.setProperty("--tail", `${Math.round(Math.max(12, Math.min(width - 12, x - left)))}px`);
          bubble.style.visibility = "visible";
        } else {
          const icon = world.celebrating ? "star" : (thought ?? (pose === "sleep" ? "sleep" : brain?.want ? "target" : undefined));
          if (icon) {
            const size = iconSize(icon);
            drawIcon(ctx, icon, Math.round(headX - size.width / 2), Math.round(headTop - size.height - 5 + Math.sin(now / 300) * 1.5));
          }
        }
      }

      const dark = darkness(sim);
      if (dark > 0.01) {
        ctx.globalCompositeOperation = "source-atop";
        ctx.globalAlpha = dark;
        ctx.fillStyle = NIGHT;
        ctx.fillRect(0, 0, WIDTH, HEIGHT);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = "source-over";
      }
      if (halos) drawLights(ctx, halos, now, Math.min(1, 0.35 + dark * 2.5));
    };

    frameId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(frameId);
  }, [scene, christmas]);

  if (error) return <p className="p-4 text-sm font-semibold text-red-700">{error}</p>;

  // Het kader is precies de kaart; het gras eromheen steekt eruit
  return (
    <div className={`relative ${className}`} style={{ aspectRatio: `${MAP_W} / ${MAP_H}` }}>
      <canvas
        ref={canvasRef}
        width={WIDTH}
        height={HEIGHT}
        role="img"
        aria-label="Balto's garden"
        className="absolute max-w-none"
        style={{
          imageRendering: "pixelated",
          left: `${(-LEFT / MAP_W) * 100}%`,
          top: `${(-TOP / MAP_H) * 100}%`,
          width: `${(WIDTH / MAP_W) * 100}%`,
          height: `${(HEIGHT / MAP_H) * 100}%`,
        }}
      />
      {speech && (
        <div ref={bubbleRef} className="pixel-frame invisible absolute left-0 top-0 w-max max-w-66 bg-white px-3.5 pb-2.5 pt-2">
          <p className="line-clamp-5 font-semibold leading-snug">{speech}</p>
          <span className="pixel-tail" aria-hidden="true" />
        </div>
      )}
    </div>
  );
}
