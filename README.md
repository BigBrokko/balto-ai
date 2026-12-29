# Balto AI

Version 1.0

Balto is a virtual black-and-tan dachshund who lives in a small 3D pixel garden. He has a modular AI brain: every second a row of small modules reads and writes a shared state, and together they decide what he feels, wants, remembers and does. Visitors can watch him live in the browser, see his brain light up while he thinks, and leave him messages.

A portfolio project inspired by Pino from Virtual Kiwi.

![Balto in his garden with the brain panel open](Previews/brain.png)

## What Balto does

- **Lives in his garden.** He walks around, eats, drinks and sleeps. Day turns into night.
- **Plays with his ball** when he's bored and has the energy.
- **Reads on his phone.** New articles come in from Wikipedia and nu.nl. He picks what fits his interests, summarises it and says what he thinks.
- **Talks with visitors** on the message board, and remembers who they are.
- **Says yes or no to requests.** "Go play with your ball" or "look up Enzo Knol" becomes a real action, depending on how tired or bored he is.
- **Plans his day.** Every morning he sets himself one to three small goals and tracks his progress.
- **Learns interests.** Articles he likes make a topic stronger, and topics he finds boring fade.
- **Asks his owner for new things.** Once an interest gets strong enough he asks for a new ability, at most once a day, for example "may I learn to draw?".
- **Reflects.** After enough events he writes short reflections about himself, which feed his plans and memories.

![The dashboard with Balto's wishes, interests and wants](Previews/dashboard.png)

## How the brain works

The brain is a list of modules that all share one `BrainState`, a kind of blackboard. Every tick (one second) the brain runs the modules in order. Each module looks at the state, may change it, and returns whether it did something. The modules that did something form the *trace* of that tick, which the frontend shows live in the brain panel.

One principle runs through the code: **the language model understands and writes text, the code decides facts.** The LLM picks an action, writes a reply or summarises an article. Whether Balto is too tired to play, whether a goal is reached, or which article matches a topic is decided by plain code.

| Module | What it does | Model |
| --- | --- | --- |
| Feelings | Stats slowly drop every tick | |
| Body | Poses, walking, speech bubbles; keeps Balto busy while he eats or sleeps | |
| Wants | Makes 1–3 goals for the day and ends yesterday's | LLM, embeddings |
| Autopilot | Eats, drinks or sleeps by itself when a stat gets critical | |
| Intention | Carries out what Balto promised a visitor | |
| Attention | Chooses the focus: a conversation, new messages, boredom or a goal | |
| Wishes | Turns a strong interest into a wish for his owner, and notices granted wishes | LLM |
| Interests | Offers an article that fits his interests | embeddings |
| People / Request | Knows the visitor; understands requests and decides yes or no | LLM |
| Memory | Finds the memories that fit the moment | embeddings |
| Decision | Chooses the next action | LLM |
| Writer | Writes the reply to a visitor | LLM |
| Reader | Reads an article: summary, topic, rating and reaction | LLM |
| Navigation | Walks to the right spot in the garden, or wanders | |
| Acting / Play | Carries out the action and applies its effects | |
| Recording | Stores what happened as an event | embeddings |
| Learning modules | Update goals, interests and what he knows about people | LLM |
| Reflection | Summarises recent events into reflections | LLM |

### Thinking budget

Balto's body and world tick every second, but when nothing is going on he only thinks with the LLM **once every 10 minutes**. Visitors always get an answer right away. When he's very bored while his mind rests, he grabs his ball by reflex, without the LLM. This keeps a hosted model cheap: with Claude Haiku 5.5 it costs a few dollars a month.

## Architecture

```
browser ──http──▶ web (Next.js, :3000) ──reads──▶ SQLite (/data/sim.db)
   │                    │                              ▲
   │                    └──POST messages──┐            │
   └──websocket /ws──▶ api (FastAPI, :8001) ───────────┘
                          │
                          ├──▶ Claude Haiku 5.5 or Ollama   (thinking and writing)
                          └──▶ Ollama: nomic-embed-text     (embeddings)
```

- **api**: Python 3.13, FastAPI, Pydantic. Runs the simulation loop, sends the brain state over a websocket four times a second, and fetches new articles every 30 minutes.
- **web**: Next.js 16, React 19, Tailwind 4. Draws Balto on a canvas over a pre-rendered garden and reads the message board, events and dashboard directly from the shared SQLite file.
- **LLM**: every model call goes through `api/core/llm.py`, which talks to Ollama or Claude depending on `LLM_PROVIDER`. Answers that need structure use a JSON schema.
- **Embeddings** always use Ollama, because Claude has no embedding model.

```
balto-ai/
├── api/
│   ├── main.py            simulation loop, endpoints and the list of brain modules
│   ├── brain/             BrainState and all brain modules
│   ├── agent/             stats, actions and their effects
│   ├── core/              database, LLM, web fetching, world map
│   ├── world/             garden map (Tiled JSON) and tiles
│   ├── grant.py           owner command for Balto's wishes
│   └── tests/
├── web/balto-ai/          Next.js frontend
│   └── scripts/garden/    turns the map into the 3D pixel garden
└── docker-compose.yml     ollama, api and web
```

## Getting started

You need Docker with Docker Compose.

1. **Settings.** Copy `.env.example` to `.env` and fill in your Anthropic API key. Without a key, set `LLM_PROVIDER=ollama` to run everything locally.
2. **No NVIDIA GPU?** Remove the `deploy:` block under `ollama` in `docker-compose.yml`, or use the override file from [Running on a server](#running-on-a-server).
3. **Download the embedding model** (once):
   ```bash
   docker compose up -d ollama
   docker compose exec ollama ollama pull nomic-embed-text
   ```
   With `LLM_PROVIDER=ollama` also pull `qwen3.5:9b` and `qwen3.5:4b`.
4. **Start:**
   ```bash
   docker compose up -d --build
   ```
5. Open <http://localhost:3000>. The full overview of everything Balto did lives at `/log`.

### Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` | `anthropic` for Claude, `ollama` for local models |
| `ANTHROPIC_API_KEY` | | Your API key; only needed for `anthropic` |
| `CLAUDE_MODEL` | `claude-haiku-5-5` | Which Claude model to use |
| `THINK_INTERVAL_MINUTES` | `10` | How often Balto thinks without a reason; `0` means every tick |

Keep your key in `.env`. It's in `.gitignore`. Also set a monthly spend limit in the Claude Console.

### Owner commands

Balto's wishes show up on the dashboard. Once you've built what he asked for, tell him he got it:

```bash
docker compose exec api uv run --no-sync python grant.py               # list wishes
docker compose exec api uv run --no-sync python grant.py 3 "Je kunt nu tekenen!"
```

Within half a minute Balto notices it, cheers and remembers it.

### Starting over

```bash
docker compose down
docker volume rm balto-ai_data
docker compose up -d --build
```

Don't use `docker compose down -v`: that also deletes the downloaded Ollama models.

## Running on a server

On a Linux server without a GPU, create a `docker-compose.override.yml` next to `docker-compose.yml`. Compose picks it up automatically.

```yaml
services:
  ollama:
    deploy: !reset null
    ports: !reset []
    restart: unless-stopped
  api:
    restart: unless-stopped
  web:
    restart: unless-stopped
```

This removes the GPU requirement, keeps Ollama off the internet and restarts everything after a reboot. Then follow steps 3 and 4 above. The browser needs to reach both port 3000 (the site) and port 8001 (the live websocket).

To update: `git pull && docker compose up -d --build`.

## Development

Backend, from `api/`:

```bash
uv run pytest
uv run pyright brain main.py core/llm.py core/web.py
uv run ruff check --ignore EXE002,I001 brain tests core/llm.py core/web.py
```

Frontend, from `web/balto-ai/`:

```bash
npm install
npm run dev
npm run lint
npm run garden   # redraw the garden after changing api/world/garden.json
```

When you run the frontend outside Docker, point `SQLITE_PATH` at the database of the api, for example `SQLITE_PATH=../../api/sim.db`.

The tests never call a real model: every LLM call is replaced by a fake, so they run in a few seconds without a key or Ollama.
