import json
import re
from services.llm_service import get_llm_client


async def run_clothing_agent(destination: str, num_days: int, weather_data: list[dict]) -> list[str]:
    client = get_llm_client()

    prompt = f"""Destination: {destination}
Duration: {num_days} days
Weather Forecast:
{json.dumps(weather_data, indent=2)}

Provide a practical clothing and packing list for this trip based on the weather.
Return ONLY a JSON array of strings. Example: ["Light jacket", "Umbrella", "Sunscreen"]
No explanation, just the JSON array."""

    async with client.messages.stream(
        model="claude-opus-4-8",
        max_tokens=1024,
        thinking={"type": "adaptive"},
        system="You are a travel packing expert. Suggest weather-appropriate clothing and essentials.",
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        message = await stream.get_final_message()

    text = next(b.text for b in message.content if b.type == "text")

    json_match = re.search(r"\[.*?\]", text, re.DOTALL)
    if json_match:
        return json.loads(json_match.group())

    return [line.strip("- •").strip() for line in text.splitlines() if line.strip()]
