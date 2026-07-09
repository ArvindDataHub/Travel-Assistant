import json
import re
from datetime import date, timedelta
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, START, END
from services.llm_service import get_llm_client
from agents.weather_agent import run_weather_agent
from agents.clothing_agent import run_clothing_agent
from agents.itinerary_agent import run_itinerary_agent


def resolve_start_date(travel_start_date: str | None) -> str:
    today = date.today()
    if not travel_start_date or travel_start_date == "next_week":
        return (today + timedelta(days=7)).isoformat()
    try:
        parsed = date.fromisoformat(travel_start_date)
        if parsed <= today:
            return (today + timedelta(days=7)).isoformat()
        return travel_start_date
    except ValueError:
        return (today + timedelta(days=7)).isoformat()


class TravelState(TypedDict):
    user_input: str
    num_days_override: Optional[int]
    destination: Optional[str]
    num_days: Optional[int]
    travel_start_date: Optional[str]
    weather_data: Optional[list]
    clothing_suggestions: Optional[list]
    itinerary: Optional[str]
    needs_clarification: bool
    clarification_question: Optional[str]
    error: Optional[str]


async def extract_info_node(state: TravelState) -> dict:
    client = get_llm_client()
    prompt = f"""Extract travel information from this message:
"{state['user_input']}"

Return ONLY a JSON object with these keys:
- destination: city/country name (or null if not found)
- num_days: number of days as integer (or null if not mentioned)
- travel_start: date as YYYY-MM-DD or "next_week" (or null if not mentioned)"""

    async with client.messages.stream(
        model="claude-opus-4-8",
        max_tokens=256,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        message = await stream.get_final_message()

    text = next(b.text for b in message.content if b.type == "text")
    json_match = re.search(r"\{.*?\}", text, re.DOTALL)
    if not json_match:
        return {"error": "Could not parse travel information from your message."}

    info = json.loads(json_match.group())
    num_days = state.get("num_days_override") or info.get("num_days")
    return {
        "destination": info.get("destination"),
        "num_days": num_days,
        "travel_start_date": info.get("travel_start"),
    }


def route_after_extraction(state: TravelState) -> str:
    if state.get("error"):
        return "error_handler"
    if not state.get("destination"):
        return "ask_destination"
    if not state.get("num_days"):
        return "ask_num_days"
    return "fetch_weather"


async def ask_destination_node(state: TravelState) -> dict:
    return {
        "needs_clarification": True,
        "clarification_question": "Where would you like to travel? Please provide the city and/or country.",
    }


async def ask_num_days_node(state: TravelState) -> dict:
    return {
        "needs_clarification": True,
        "clarification_question": f"How many days are you planning to stay in {state.get('destination')}?",
    }


async def fetch_weather_node(state: TravelState) -> dict:
    start_date = resolve_start_date(state.get("travel_start_date"))
    weather_data = await run_weather_agent(state["destination"], state["num_days"], start_date)
    return {"weather_data": weather_data, "travel_start_date": start_date}


async def suggest_clothing_node(state: TravelState) -> dict:
    suggestions = await run_clothing_agent(
        state["destination"], state["num_days"], state["weather_data"]
    )
    return {"clothing_suggestions": suggestions}


async def generate_itinerary_node(state: TravelState) -> dict:
    itinerary = await run_itinerary_agent(
        state["destination"], state["num_days"], state["weather_data"], state.get("travel_start_date")
    )
    return {"itinerary": itinerary}


async def error_handler_node(state: TravelState) -> dict:
    return {
        "needs_clarification": True,
        "clarification_question": "I couldn't understand your request. Please include a destination and number of days. Example: 'I'm visiting Paris for 5 days next week'.",
    }


def build_graph():
    builder = StateGraph(TravelState)

    builder.add_node("extract_info", extract_info_node)
    builder.add_node("ask_destination", ask_destination_node)
    builder.add_node("ask_num_days", ask_num_days_node)
    builder.add_node("fetch_weather", fetch_weather_node)
    builder.add_node("suggest_clothing", suggest_clothing_node)
    builder.add_node("generate_itinerary", generate_itinerary_node)
    builder.add_node("error_handler", error_handler_node)

    builder.add_edge(START, "extract_info")
    builder.add_conditional_edges(
        "extract_info",
        route_after_extraction,
        {
            "fetch_weather": "fetch_weather",
            "ask_destination": "ask_destination",
            "ask_num_days": "ask_num_days",
            "error_handler": "error_handler",
        },
    )
    builder.add_edge("ask_destination", END)
    builder.add_edge("ask_num_days", END)
    builder.add_edge("error_handler", END)
    builder.add_edge("fetch_weather", "suggest_clothing")
    builder.add_edge("suggest_clothing", "generate_itinerary")
    builder.add_edge("generate_itinerary", END)

    return builder.compile()


travel_graph = build_graph()
