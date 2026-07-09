# Travel Assistant

A multi-agent AI travel assistant that turns a plain-language trip request into a complete travel plan — weather forecast, packing list, and a day-by-day itinerary — all in a single API call.

Built with **FastAPI**, **LangGraph**, and **Claude** (claude-opus-4-8 with extended thinking).

---

## What it does

Send a message like _"I'm visiting Tokyo for 7 days starting next Monday"_ and get back:

- **Weather forecast** — day-by-day temperatures and conditions for your exact travel dates
- **Packing list** — clothing and essentials tailored to the forecast
- **Itinerary** — morning / afternoon / evening activities planned around the weather (outdoor on sunny days, museums on rainy ones)

If your message is missing the destination or trip length, the API asks a clarifying question instead of guessing.

---

## Architecture

```
POST /api/travel/plan
        │
        ▼
  [extract_info]  ──── Claude parses destination, days, start date
        │
        ├─ missing destination? ──► [ask_destination] ──► response (clarification)
        ├─ missing days?        ──► [ask_num_days]    ──► response (clarification)
        │
        ▼
  [fetch_weather]   ── Open-Meteo API (free, no key required)
        │
        ▼
  [suggest_clothing] ── Claude → JSON packing list
        │
        ▼
  [generate_itinerary] ── Claude → markdown day-by-day plan
        │
        ▼
     response
```

The graph is built with **LangGraph** (`StateGraph`). Each node receives the shared `TravelState` and returns a partial update. All Claude calls use `thinking: {"type": "adaptive"}` (extended thinking) for higher-quality reasoning.

---

## Requirements

- Python 3.14+
- [`uv`](https://docs.astral.sh/uv/) package manager
- An [Anthropic API key](https://console.anthropic.com/)

---

## Setup

```bash
# 1. Clone and enter the repo
git clone <repo-url>
cd TravelAssistant

# 2. Install dependencies
uv sync

# 3. Configure environment
cp .env.example .env
# Edit .env and set your ANTHROPIC_API_KEY
```

**.env**
```env
ANTHROPIC_API_KEY=your_api_key_here

# Optional: override the Anthropic API base URL (e.g. for a proxy)
# ANTHROPIC_BASE_URL=https://api.anthropic.com
```

---

## Running

```bash
uv run uvicorn main:app --reload
```

The API starts at `http://localhost:8000`.  
Interactive docs (Swagger UI) are available at `http://localhost:8000/docs`.

---

## API

### `POST /api/travel/plan`

**Request**
```json
{
  "message": "I want to visit Paris for 5 days next week",
  "num_days": null
}
```

| Field | Type | Description |
|---|---|---|
| `message` | `string` | Natural-language trip description |
| `num_days` | `integer` \| `null` | Override trip length extracted from message |

**Response — full plan**
```json
{
  "needs_clarification": false,
  "destination": "Paris",
  "num_days": 5,
  "weather_forecast": [
    {
      "date": "2025-07-14",
      "temp_min": 18.2,
      "temp_max": 27.5,
      "precipitation_mm": 0.0,
      "description": "Clear sky"
    }
  ],
  "clothing_suggestions": [
    "Light breathable shirts",
    "Comfortable walking shoes",
    "Compact umbrella"
  ],
  "itinerary": "**Day 1 — 2025-07-14 (Clear sky)**\n\nMorning: ..."
}
```

**Response — clarification needed**
```json
{
  "needs_clarification": true,
  "clarification_question": "Where would you like to travel? Please provide the city and/or country."
}
```

When `needs_clarification` is `true`, re-submit the request with the missing information incorporated into the `message`.

---

## Project Structure

```
TravelAssistant/
├── main.py                   # FastAPI app entry point
├── api/
│   └── routes.py             # POST /api/travel/plan endpoint
├── agents/
│   ├── orchestrator.py       # LangGraph graph + TravelState
│   ├── weather_agent.py      # Delegates to weather_service
│   ├── clothing_agent.py     # Claude → packing list
│   └── itinerary_agent.py    # Claude → day-by-day itinerary
├── models/
│   └── schemas.py            # Pydantic request/response models
├── services/
│   ├── llm_service.py        # Singleton AsyncAnthropic client
│   └── weather_service.py    # Open-Meteo geocoding + forecast
├── pyproject.toml
└── .env.example
```

---

## Dependencies

| Package | Purpose |
|---|---|
| `fastapi` | HTTP API framework |
| `uvicorn` | ASGI server |
| `langgraph` | Multi-agent graph orchestration |
| `anthropic` | Claude API client |
| `httpx` | Async HTTP (Open-Meteo weather API) |
| `python-dotenv` | `.env` file loading |

Weather data is sourced from the [Open-Meteo API](https://open-meteo.com/) — free and no API key required. Forecasts are available up to 16 days ahead.
