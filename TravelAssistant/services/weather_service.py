import httpx
from datetime import date, timedelta

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight showers", 81: "Moderate showers", 82: "Heavy showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with heavy hail",
}


async def get_coordinates(destination: str) -> tuple[float, float, str]:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            GEOCODING_URL,
            params={"name": destination, "count": 1, "language": "en", "format": "json"},
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("results"):
            raise ValueError(f"Could not find location: {destination}")
        result = data["results"][0]
        return result["latitude"], result["longitude"], result.get("name", destination)


async def get_weather_forecast(destination: str, num_days: int = 7, start_date: str | None = None) -> list[dict]:
    lat, lon, _ = await get_coordinates(destination)

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weathercode",
        "timezone": "auto",
    }

    if start_date:
        end_date = (date.fromisoformat(start_date) + timedelta(days=num_days - 1)).isoformat()
        params["start_date"] = start_date
        params["end_date"] = end_date
    else:
        params["forecast_days"] = min(num_days, 16)

    async with httpx.AsyncClient() as client:
        resp = await client.get(FORECAST_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    daily = data["daily"]
    forecasts = []
    for i in range(min(num_days, len(daily["time"]))):
        code = daily["weathercode"][i]
        forecasts.append({
            "date": daily["time"][i],
            "temp_max": daily["temperature_2m_max"][i],
            "temp_min": daily["temperature_2m_min"][i],
            "precipitation_mm": daily["precipitation_sum"][i] or 0.0,
            "description": WMO_CODES.get(code, "Unknown"),
        })
    return forecasts
