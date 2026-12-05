import asyncio
import traceback
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from agent.agent import Balto, Stats
from core.db import init_db, store_event, save_state, load_state, add_message
from core.loop import SimState


init_db()
last_state = load_state()
if last_state != {}:
    sim_state = SimState(last_state.get("tick", 0), last_state.get("day", 0))
    balto = Balto("qwen3.5:9b", Stats(last_state.get("mood", 100), last_state.get("energy", 100), last_state.get("fullness", 100), last_state.get("hydration", 100), last_state.get("excitement", 100)))
else:
    sim_state = SimState()
    balto = Balto("qwen3.5:9b", Stats())



class Message(BaseModel):
    user: str = Field(default="Anoniem", max_length=30)
    message: str = Field(min_length=1, max_length=500)

TICK = 1

async def simulation_loop():
    while True:
        try:
            sim_state.update()
            output = await asyncio.to_thread(balto.step, "")
            print(f"output = {output}\n\n")
            if output is None:
                print("Balto deed deze tick niets (ongeldig antwoord), tick overgeslagen")
                await asyncio.sleep(TICK)
                continue
            await asyncio.to_thread(
                store_event,
                str(output.get("text")),
                sim_state.tick,
                sim_state.day,
                int(output.get("importance", 1)),
            )
            reply = output.get("reply")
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
                await asyncio.to_thread(save_state, {
                    "tick": sim_state.tick,
                    "day": sim_state.day,
                    "mood": balto.stats.mood,
                    "energy": balto.stats.energy,
                    "fullness": balto.stats.fullness,
                    "hydration": balto.stats.hydration,
                    "excitement": balto.stats.excitement
                })
            await asyncio.sleep(TICK)
        except Exception:   # noqa: BLE001
            traceback.print_exc()
            await asyncio.sleep(1)
        await asyncio.sleep(TICK)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(simulation_loop())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Simulation API"}

@app.get("/simulation-state")
def read_simulation_state():
    return get_simulation_state()

def get_simulation_state():
    return {
        "tick": sim_state.tick,
        "day": sim_state.day,
        "ticks_in_day": sim_state.ticks_in_day,
        "tick_duration": sim_state.tick_duration,
        "stats": balto.stats.return_stats()
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(get_simulation_state())
            await asyncio.sleep(TICK)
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