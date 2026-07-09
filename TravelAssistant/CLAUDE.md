# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Multi-agent AI travel assistant that takes a natural-language travel request and returns a weather forecast, clothing packing list, and day-by-day itinerary. Built with FastAPI + LangGraph + Anthropic Claude.

## Setup & Environment

Uses `uv` for dependency management and requires Python 3.14.

```bash
# Install dependencies
uv sync

# Create .env from example and fill in your key
cp .env.example .env
```

Required env vars (see `.env.example`):
- `ANTHROPIC_API_KEY` — mandatory
- `ANTHROPIC_BASE_URL` — optional proxy override

## Running the Server

```bash
uv run uvicorn main:app --reload
# or
uv run python main.py
```

API available at `http://localhost:8000`. Interactive docs at `/docs`.

## Architecture

### Request Flow

```
POST /api/travel/plan
  └─ api/routes.py         → builds initial LangGraph state
       └─ agents/orchestrator.py  → LangGraph StateGraph
            ├─ extract_info_node  → calls Claude (claude-opus-4-8) to parse destination/days/date
            ├─ route_after_extraction  → conditional: clarify or proceed
            ├─ fetch_weather_node → agents/weather_agent.py → services/weather_service.py
            │                        (Open-Meteo geocoding + forecast APIs, no key needed)
            ├─ suggest_clothing_node → agents/clothing_agent.py → Claude (returns JSON array)
            └─ generate_itinerary_node → agents/itinerary_agent.py → Claude (returns markdown text)
```

### Key Design Decisions

- **LangGraph `TravelState`** (`agents/orchestrator.py:25`) is the single shared state dict flowing through all nodes. All nodes return partial dicts that get merged into state.
- **Clarification loop**: if destination or `num_days` is missing after extraction, the graph routes to an `ask_*` node and terminates early with `needs_clarification: True`. The client is expected to re-submit with the clarified info.
- **`num_days_override`** in `TravelRequest` lets callers hard-code the trip length regardless of what the LLM extracts from the message.
- **All Claude calls use `thinking: {"type": "adaptive"}`** (extended thinking) on `claude-opus-4-8`. This affects latency and token cost.
- **Weather data** comes from the free Open-Meteo API (no auth). Forecast is capped at 16 days ahead.
- The Anthropic client is a singleton initialized lazily in `services/llm_service.py`.

### Module Map

| Path | Responsibility |
|---|---|
| `main.py` | FastAPI app, CORS, router mount |
| `api/routes.py` | Single POST endpoint, maps HTTP ↔ graph |
| `models/schemas.py` | Pydantic models: `TravelRequest`, `TravelAssistantResponse`, `DailyWeather` |
| `agents/orchestrator.py` | LangGraph graph definition and `TravelState` |
| `agents/weather_agent.py` | Thin wrapper delegating to `weather_service` |
| `agents/clothing_agent.py` | Claude call → JSON array of packing items |
| `agents/itinerary_agent.py` | Claude call → markdown itinerary string |
| `services/llm_service.py` | Singleton `AsyncAnthropic` client factory |
| `services/weather_service.py` | Open-Meteo HTTP calls, WMO code mapping |
