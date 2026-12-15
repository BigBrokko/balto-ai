import heapq
import json
import random
from dataclasses import dataclass
from pathlib import Path

WORLD_DIR = Path(__file__).resolve().parent.parent / "world"
WORLD_FILE = WORLD_DIR / "garden.json"

Tile = tuple[int, int]


@dataclass(frozen=True)
class Place:
    name: str
    tile: Tile
    face: str


class World:
    def __init__(self, data: dict):
        self.data = data
        self.width: int = data["width"]
        self.height: int = data["height"]
        tile_w, tile_h = data["tilewidth"], data["tileheight"]
        layers = {layer["name"]: layer for layer in data["layers"]}

        walls = layers["walls"]["data"]
        self.blocked = {(i % self.width, i // self.width) for i, gid in enumerate(walls) if gid}

        self.start: Tile = (self.width // 2, self.height // 2)
        self.ball_start: Tile | None = None
        self.places: dict[str, Place] = {}
        for obj in layers["places"]["objects"]:
            props = {p["name"]: p["value"] for p in obj.get("properties", [])}
            tile = (int(obj["x"] // tile_w), int(obj["y"] // tile_h))
            if obj["name"] == "start":
                self.start = tile
            if obj["name"] == "bal":
                self.ball_start = tile
            for action in props.get("actions", "").split(","):
                if action.strip():
                    self.places[action.strip()] = Place(obj["name"], tile, props.get("face", "right"))

    @classmethod
    def load(cls, path: Path = WORLD_FILE) -> "World":
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f))

    def walkable(self, tile: Tile) -> bool:
        x, y = tile
        return 0 <= x < self.width and 0 <= y < self.height and tile not in self.blocked

    def neighbours(self, tile: Tile) -> list[Tile]:
        x, y = tile
        return [t for t in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)) if self.walkable(t)]

    def find_path(self, start: Tile, goal: Tile) -> list[Tile] | None:
        if start == goal:
            return []
        if not self.walkable(goal):
            return None

        def distance(tile: Tile) -> int:
            return abs(tile[0] - goal[0]) + abs(tile[1] - goal[1])

        frontier = [(distance(start), 0, start)]
        came_from: dict[Tile, Tile] = {}
        cost = {start: 0}
        while frontier:
            _, _, current = heapq.heappop(frontier)
            if current == goal:
                path = [current]
                while path[-1] in came_from and came_from[path[-1]] != start:
                    path.append(came_from[path[-1]])
                return path[::-1]
            for nxt in self.neighbours(current):
                new_cost = cost[current] + 1
                if new_cost < cost.get(nxt, new_cost + 1):
                    cost[nxt] = new_cost
                    came_from[nxt] = current
                    heapq.heappush(frontier, (new_cost + distance(nxt), new_cost, nxt))
        return None

    def spots_beside(self, tile: Tile) -> list[Place]:
        x, y = tile
        options = [((x - 1, y), "right"), ((x + 1, y), "left"), ((x, y + 1), "right"), ((x, y - 1), "right")]
        return [Place("bal", spot, face) for spot, face in options if self.walkable(spot)]

    def random_tile_near(self, tile: Tile, radius: int, rng: random.Random) -> Tile | None:
        x, y = tile
        candidates = [
            (cx, cy)
            for cx in range(x - radius, x + radius + 1)
            for cy in range(y - radius, y + radius + 1)
            if (cx, cy) != tile and self.walkable((cx, cy))
        ]
        return rng.choice(candidates) if candidates else None
