import json
from services.llm_service import get_llm_client


async def run_itinerary_agent(destination: str, num_days: int, weather_data: list[dict], start_date: str | None = None) -> str:
    client = get_llm_client()

    date_note = f"The trip starts on {start_date}." if start_date else ""

    prompt = f"""Create a detailed {num_days}-day travel itinerary for {destination}.
{date_note}

Weather Forecast (dates shown are actual travel dates):
{json.dumps(weather_data, indent=2)}

Requirements:
- Label each day with its actual date from the forecast (e.g. "Day 1 — {weather_data[0]['date'] if weather_data else 'date'}")
- Plan outdoor activities on clear/sunny days
- Schedule indoor activities (museums, restaurants) on rainy or bad weather days
- Include morning, afternoon, and evening activities for each day
- Suggest specific local attractions, restaurants, and experiences
- Add practical tips per day (transport, opening hours, etc.)"""

    async with client.messages.stream(
        model="claude-opus-4-8",
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system="You are an expert travel planner. Create engaging, weather-aware day-by-day itineraries.",
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        message = await stream.get_final_message()

    return next(b.text for b in message.content if b.type == "text")
