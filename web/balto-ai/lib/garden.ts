import data from "./garden.json";

export type GardenObject = { z: number; x: number; y: number; w: number; h: number };

// Gemaakt door scripts/garden/render.mjs, in beeldpixels
export const GARDEN = {
  ...data,
  mapWidth: data.columns * data.tile,
  mapHeight: data.rows * data.tile,
};

export const GROUND = { summer: "#69b551", christmas: "#dce6f1" };
export const NIGHT = "#101848";
