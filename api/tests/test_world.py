import random
from itertools import pairwise

import pytest

from agent.actions import EXECUTER
from core.world import World


def small_world(rows: list[str], places: list[dict] | None = None) -> World:
    height, width = len(rows), len(rows[0])
    walls = [1 if c == "#" else 0 for row in rows for c in row]
    return World({
        "width": width, "height": height, "tilewidth": 16, "tileheight": 16,
        "layers": [
            {"name": "walls", "type": "tilelayer", "data": walls},
            {"name": "places", "type": "objectgroup", "objects": places or []},
        ],
    })


def place(name: str, x: int, y: int, actions: str = "", face: str = "right") -> dict:
    props = [{"name": "face", "value": face}]
    if actions:
        props.append({"name": "actions", "value": actions})
    return {"name": name, "x": x * 16 + 8, "y": y * 16 + 8, "properties": props}


@pytest.fixture(scope="module")
def garden() -> World:
    return World.load()


ANYWHERE = {"skip", "read_article"}


def test_every_place_action_exists_in_the_game(garden):
    assert set(garden.places) | {"play"} == set(EXECUTER) - ANYWHERE


def test_reading_happens_wherever_balto_is(garden):
    assert "read_article" not in garden.places


def test_ball_lies_somewhere_balto_can_reach(garden):
    assert garden.ball_start is not None
    spots = garden.spots_beside(garden.ball_start)
    assert spots
    assert any(garden.find_path(garden.start, spot.tile) is not None for spot in spots)


def test_spots_beside_face_the_ball():
    world = small_world(["...", ".#.", "..."])
    spots = {spot.tile: spot.face for spot in world.spots_beside((0, 0))}
    assert spots == {(1, 0): "left", (0, 1): "right"}


def test_every_place_is_reachable_from_the_start(garden):
    assert garden.walkable(garden.start)
    for action, spot in garden.places.items():
        assert garden.find_path(garden.start, spot.tile) is not None, f"{action} at {spot.name} is unreachable"


def test_fence_blocks_the_edges(garden):
    assert not garden.walkable((0, 0))
    assert not garden.walkable((garden.width - 1, 5))


def test_places_are_read_from_objects():
    world = small_world(["...", "..."], [place("start", 0, 0), place("prikbord", 2, 1, "read_message_board, reply_to_message", "left")])

    assert world.start == (0, 0)
    assert world.places["reply_to_message"].tile == (2, 1)
    assert world.places["read_message_board"].face == "left"


def test_path_goes_around_walls():
    world = small_world([
        ".....",
        ".###.",
        ".....",
    ])
    path = world.find_path((0, 1), (4, 1))

    assert path is not None
    assert len(path) == 6
    assert path[-1] == (4, 1)
    assert all(world.walkable(t) for t in path)
    steps = [(0, 1), *path]
    assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in pairwise(steps))


def test_no_path_when_enclosed():
    world = small_world([
        ".#.",
        "##.",
        "...",
    ])
    assert world.find_path((0, 0), (2, 2)) is None
    assert world.find_path((2, 2), (1, 0)) is None


def test_path_to_self_is_empty():
    assert small_world(["..."]).find_path((1, 0), (1, 0)) == []


def test_random_tile_is_walkable_and_nearby():
    world = small_world([".#...", ".#...", "....."])
    rng = random.Random(1)
    for _ in range(20):
        tile = world.random_tile_near((3, 1), 1, rng)
        assert tile is not None
        assert world.walkable(tile)
        assert abs(tile[0] - 3) <= 1 and abs(tile[1] - 1) <= 1
