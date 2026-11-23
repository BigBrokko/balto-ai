import asyncio
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from agent.agent import Balto, Stats
from core.db import init_db, store_event
from core.loop import SimState

sim_state = SimState()
balto = Balto("qwen3.5:4b", Stats())


TICK = 1/30

async def simulation_loop():
    while True:
        try:
            sim_state.update()
            output = balto.step("")
            store_event(str(output), sim_state.tick, sim_state.day, 1)
            await asyncio.sleep(TICK)
        except Exception:   # noqa: BLE001
            traceback.print_exc()
            await asyncio.sleep(1)
        await asyncio.sleep(TICK)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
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
