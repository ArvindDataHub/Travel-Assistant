from services.weather_service import get_weather_forecast


async def run_weather_agent(destination: str, num_days: int, start_date: str | None = None) -> list[dict]:
    return await get_weather_forecast(destination, num_days, start_date)
