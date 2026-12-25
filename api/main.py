import asyncio
import os
import traceback
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from agent.agent import Stats
from brain.brain import Brain
from brain.state import BrainState
from brain.modules.autopilot import AutopilotModule
from brain.modules.feelings import FeelingsModule
from brain.modules.decision import DecisionModule
from brain.modules.acting import ActingModule
from brain.modules.memory import MemoryModule
from brain.modules.attention import AttentionModule
from brain.modules.writer import WriterModule
from brain.modules.people import PeopleLearningModule, PeopleModule
from brain.modules.recording import RecordingModule
from brain.modules.reflection import ReflectionModule
from brain.modules.interests import InterestsLearningModule, InterestsModule
from brain.modules.reader import ReaderModule
from brain.modules.body import BodyModule
from brain.modules.navigation import NavigationModule
from brain.modules.play import PlayModule
from brain.modules.wants import WantsModule, WantsTracker
from brain.modules.wishes import WishesModule
from brain.modules.requests import IntentionModule, RequestModule
from core.db import init_db, save_state, load_state, add_message
from core.web import refresh_articles
from core.world import WORLD_DIR, World
from core.loop import SimState


MODEL = "qwen3.5:9b"
READER_MODEL = "qwen3.5:4b"
THINK_EVERY = float(os.getenv("THINK_INTERVAL_MINUTES", "10")) * 60

init_db()
world = World.load()
last_state = load_state()
if last_state != {}:
    sim_state = SimState(last_state.get("tick", 0), last_state.get("day", 0))
    stats = Stats(
        last_state.get("mood", 100),
        last_state.get("energy", 100),
        last_state.get("fullness", 100),
        last_state.get("hydration", 100),
        last_state.get("excitement", 100),
    )
else:
    sim_state = SimState()
    stats = Stats()

saved_x, saved_y = last_state.get("x"), last_state.get("y")
position = (saved_x, saved_y) if saved_x is not None and saved_y is not None and world.walkable((saved_x, saved_y)) else world.start

brain = Brain(
    state=BrainState(stats=stats, position=position, ball=world.ball_start or world.start),
    modules=[
        FeelingsModule(),
        BodyModule(),
        WantsModule(MODEL, ticks_in_day=sim_state.ticks_in_day),
        AutopilotModule(),
        IntentionModule(),
        AttentionModule(),
        WishesModule(MODEL, ticks_in_day=sim_state.ticks_in_day),
        InterestsModule(ticks_in_day=sim_state.ticks_in_day),
        PeopleModule(),
        RequestModule(MODEL),
        MemoryModule(ticks_in_day=sim_state.ticks_in_day),
        DecisionModule(MODEL, think_every=THINK_EVERY),
        WriterModule(MODEL),
        ReaderModule(READER_MODEL),
        NavigationModule(world),
        ActingModule(),
        PlayModule(world),
        RecordingModule(),
        WantsTracker(),
        InterestsLearningModule(),
        PeopleLearningModule(MODEL),
        ReflectionModule(MODEL),
    ],
)


class Message(BaseModel):
    user: str = Field(default="Anonymous", max_length=30)
    message: str = Field(min_length=1, max_length=500)

TICK = 1
WS_INTERVAL = 0.25
FEED_INTERVAL = 30 * 60


async def feed_loop():
    while True:
        try:
            added = await asyncio.to_thread(refresh_articles)
            print(f"{added} nieuwe artikelen op Balto's leeslijst")
        except Exception:   # noqa: BLE001
            traceback.print_exc()
        await asyncio.sleep(FEED_INTERVAL)


async def simulation_loop():
    while True:
        try:
            sim_state.update()
            output = await asyncio.to_thread(brain.step, sim_state.tick, sim_state.day)
            print(f"trace = {brain.state.trace}")
            print(f"output = {output}\n\n")
            reply = output.get("reply") if output else None
            if reply:
                await asyncio.to_thread(
                    add_message,
                    day=sim_state.day,
                    tick=sim_state.tick,
                    user="Balto",
                    text=f"@{reply['to']} {reply['message']}",
                    read=True,
                )
            if sim_state.tick % 10 == 0:
                current = brain.state.stats
                await asyncio.to_thread(save_state, {
                    "tick": sim_state.tick,
                    "day": sim_state.day,
                    "mood": current.mood,
                    "energy": current.energy,
                    "fullness": current.fullness,
                    "hydration": current.hydration,
                    "excitement": current.excitement,
                    "x": brain.state.position[0],
                    "y": brain.state.position[1],
                })

        except Exception:   # noqa: BLE001
            traceback.print_exc()
            await asyncio.sleep(1)
        await asyncio.sleep(TICK)

@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = [asyncio.create_task(simulation_loop()), asyncio.create_task(feed_loop())]
    yield
    for task in tasks:
        task.cancel()

app = FastAPI(lifespan=lifespan)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Simulation API"}

@app.get("/world")
def read_world():
    return world.data

@app.get("/world/tiles.png")
def read_world_tiles():
    return FileResponse(WORLD_DIR / "tiles.png", media_type="image/png")

@app.get("/simulation-state")
def read_simulation_state():
    return get_simulation_state()

def get_simulation_state():
    return {
        "tick": sim_state.tick,
        "day": sim_state.day,
        "ticks_in_day": sim_state.ticks_in_day,
        "tick_duration": sim_state.tick_duration,
        "stats": brain.state.stats.return_stats(),
        "brain": brain.snapshot(),
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(get_simulation_state())
            await asyncio.sleep(WS_INTERVAL)
    except WebSocketDisconnect:
        print("Client disconnected")

@app.post("/messages", status_code=201)
def add_message_to_board(message: Message):
    return add_message(
        day=sim_state.day,
        tick=sim_state.tick,
        user=message.user,
        text=message.message,
    )