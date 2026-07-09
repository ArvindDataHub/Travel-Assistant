from pydantic import BaseModel, ConfigDict
from typing import Optional, List


class TravelRequest(BaseModel):
    message: str
    num_days: Optional[int] = None


class DailyWeather(BaseModel):
    model_config = ConfigDict(extra="ignore")

    date: str
    temp_min: float
    temp_max: float
    precipitation_mm: float
    description: str


class TravelAssistantResponse(BaseModel):
    needs_clarification: bool = False
    clarification_question: Optional[str] = None
    destination: Optional[str] = None
    num_days: Optional[int] = None
    weather_forecast: Optional[List[DailyWeather]] = None
    clothing_suggestions: Optional[List[str]] = None
    itinerary: Optional[str] = None
