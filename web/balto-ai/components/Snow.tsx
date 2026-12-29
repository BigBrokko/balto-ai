"use client";

import { useEffect, useRef } from "react";

type Flake = { x: number; y: number; r: number; speed: number; phase: number };

const MAX_FLAKES = 150;
const FRAME_MS = 1000 / 30;
const RESOLUTION = 0.5;

export default function Snow() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d")!;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let flakes: Flake[] = [];

    const resize = () => {
      canvas.width = Math.round(canvas.clientWidth * RESOLUTION);
      canvas.height = Math.round(canvas.clientHeight * RESOLUTION);
      const count = Math.min(MAX_FLAKES, Math.round((canvas.width * canvas.height) / (12000 * RESOLUTION * RESOLUTION)));
      flakes = Array.from({ length: count }, () => ({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        r: (1 + Math.random() * 2.2) * RESOLUTION,
        speed: 0.4 + Math.random() * 0.9,
        phase: Math.random() * Math.PI * 2,
      }));
    };

    const draw = (now: number) => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "rgba(255, 255, 255, 0.9)";
      for (const f of flakes) {
        const x = f.x + Math.sin(now / 1500 + f.phase) * 12 * f.r;
        const size = Math.max(1, Math.round(f.r * 2));
        ctx.fillRect(Math.round(x), Math.round(f.y), size, size);
      }
    };

    let last = performance.now();
    let frameId = 0;
    const tick = (now: number) => {
      frameId = requestAnimationFrame(tick);
      if (now - last < FRAME_MS - 2) return;
      const dt = Math.min(100, now - last) / 16;
      last = now;
      for (const f of flakes) {
        f.y += f.speed * f.r * 0.6 * dt;
        if (f.y > canvas.height + 4) {
          f.y = -4;
          f.x = Math.random() * canvas.width;
        }
      }
      draw(now);
    };

    resize();
    window.addEventListener("resize", resize);
    if (still) draw(0);
    else frameId = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frameId);
      window.removeEventListener("resize", resize);
    };
  }, []);

  return <canvas ref={canvasRef} className="pointer-events-none absolute inset-0 h-full w-full [image-rendering:pixelated]" aria-hidden="true" />;
}
