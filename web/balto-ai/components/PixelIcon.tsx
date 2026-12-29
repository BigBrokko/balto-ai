const COLORS: Record<string, string> = {
  k: "#1f2a44",
  w: "#ffffff",
  b: "#3d7be0",
  p: "#ff9fb8",
  d: "#d9587f",
  g: "#3fae5a",
  y: "#ffc21a",
  r: "#e0424f",
};

const ICONS = {
  chat: [
    "................",
    "................",
    ".kkkkkkkkkkkkkk.",
    ".kwwwwwwwwwwwwk.",
    ".kwwwwwwwwwwwwk.",
    ".kwwbbwbbwbbwwk.",
    ".kwwbbwbbwbbwwk.",
    ".kwwwwwwwwwwwwk.",
    ".kwwwwwwwwwwwwk.",
    ".kkkkwwkkkkkkkk.",
    "....kwwk........",
    "....kwk.........",
    "....kk..........",
    "................",
    "................",
    "................",
  ],
  brain: [
    "................",
    "....kkk..kkk....",
    "...kpppkkpppk...",
    "..kppdppkppppk..",
    ".kppppdpkpdpppk.",
    ".kpdppppkppdppk.",
    "kppdpppdkppppppk",
    "kpppdppdkpdppdpk",
    "kpppppppkpdpdppk",
    "kpdppdppkppppppk",
    ".kppddppkppddpk.",
    ".kpppppdkpdpppk.",
    "..kpdpppkpppdk..",
    "...kpppkkpppk...",
    "....kkk..kkk....",
    "................",
  ],
  stats: [
    "................",
    "...........kkkk.",
    "...........kggk.",
    "...........kggk.",
    "......kkkk.kggk.",
    "......kyyk.kggk.",
    "......kyyk.kggk.",
    "......kyyk.kggk.",
    ".kkkk.kyyk.kggk.",
    ".krrk.kyyk.kggk.",
    ".krrk.kyyk.kggk.",
    ".krrk.kyyk.kggk.",
    ".krrk.kyyk.kggk.",
    ".kkkk.kkkk.kkkk.",
    "................",
    "................",
  ],
  dashboard: [
    "................",
    "...kkk....kkk...",
    "..kyyyk..kyyyk..",
    "..kykyykkyykyk..",
    "...kyyyyyyyyk...",
    ".kkkkkkyykkkkkk.",
    ".krrrrkyykrrrrk.",
    ".krrrrkyykrrrrk.",
    ".kkkkkkyykkkkkk.",
    "..krrrkyykrrrk..",
    "..krrrkyykrrrk..",
    "..krrrkyykrrrk..",
    "..krrrkyykrrrk..",
    "..krrrkyykrrrk..",
    "..kkkkkkkkkkkk..",
    "................",
  ],
  // kleine tekens boven Balto's hoofd
  thinking: [
    "...kkkkkkk...",
    ".kkwwwwwwwkk.",
    "kwwwwwwwwwwwk",
    "kwbbwbbwbbwwk",
    "kwbbwbbwbbwwk",
    "kwwwwwwwwwwwk",
    ".kkwwwwwwwkk.",
    "...kkkkkkk...",
    "..kwk........",
    "..kkk........",
    "kk...........",
  ],
  writing: [
    ".........kk..",
    "........krrk.",
    ".......kwrrrk",
    "......kywwrk.",
    ".....kyyywk..",
    "....kyyyyk...",
    "...kyyyyk....",
    "..kyyyyk.....",
    ".kwyyyk......",
    ".kwwyk.......",
    "kkwkk........",
    "kkk..........",
  ],
  idea: [
    "..kkkkk..",
    ".kyyyyyk.",
    "kyywyyyyk",
    "kywyyyyyk",
    "kyyyyyyyk",
    "kyyyyyyyk",
    ".kyyyyyk.",
    "..kyyyk..",
    "..kwwwk..",
    "..kwwwk..",
    "...kkk...",
  ],
  person: [
    "...kkkk...",
    "..kppppk..",
    "..kpkpkk..",
    "..kppppk..",
    "...kppk...",
    ".kkbbbbkk.",
    "kbbbbbbbbk",
    "kbbbbbbbbk",
    "kkkkkkkkkk",
  ],
  target: [
    "...kkkkk...",
    ".kkrrrrrkk.",
    ".krwwwwwrk.",
    "krwwrrrwwrk",
    "krwrrrrrwrk",
    "krwrrwrrwrk",
    "krwrrrrrwrk",
    "krwwrrrwwrk",
    ".krwwwwwrk.",
    ".kkrrrrrkk.",
    "...kkkkk...",
  ],
  sleep: [
    ".......kkkkkk",
    ".......kwwwwk",
    ".......kkkwwk",
    "........kwwk.",
    "kkkkkk.kwwkkk",
    "kwwwwk.kwwwwk",
    "kkkwwk.kkkkkk",
    ".kwwk........",
    "kwwkkk.......",
    "kwwwwk.......",
    "kkkkkk.......",
  ],
  star: [
    ".....kk.....",
    "....kyyk....",
    "....kyyk....",
    "kkkkyyyykkkk",
    "kyyyywyyyyyk",
    ".kyywyyyyyk.",
    "..kyyyyyyk..",
    "..kyyyyyyk..",
    ".kyyyyyyyyk.",
    ".kyyykkyyyk.",
    ".kykk..kkyk.",
    ".kk......kk.",
  ],
} satisfies Record<string, string[]>;

export type IconName = keyof typeof ICONS;

export function drawIcon(ctx: CanvasRenderingContext2D, name: IconName, x: number, y: number) {
  ICONS[name].forEach((row, dy) => {
    for (let dx = 0; dx < row.length; dx++) {
      const color = COLORS[row[dx]];
      if (!color) continue;
      ctx.fillStyle = color;
      ctx.fillRect(x + dx, y + dy, 1, 1);
    }
  });
}

export function iconSize(name: IconName) {
  return { width: ICONS[name][0].length, height: ICONS[name].length };
}

export default function PixelIcon({ name, size = 32 }: { name: IconName; size?: number }) {
  const { width, height } = iconSize(name);
  const paths = new Map<string, string>();
  ICONS[name].forEach((row, y) => {
    [...row].forEach((key, x) => {
      if (COLORS[key]) paths.set(key, `${paths.get(key) ?? ""}M${x} ${y}h1v1h-1z`);
    });
  });

  return (
    <svg width={size} height={(size * height) / width} viewBox={`0 0 ${width} ${height}`} shapeRendering="crispEdges" aria-hidden="true">
      {[...paths].map(([key, d]) => (
        <path key={key} d={d} fill={COLORS[key]} />
      ))}
    </svg>
  );
}
