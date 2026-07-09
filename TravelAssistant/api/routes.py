from fastapi import APIRouter, HTTPException
from models.schemas import TravelRequest, TravelAssistantResponse, DailyWeather
from agents.orchestrator import travel_graph

router = APIRouter(prefix="/api/travel", tags=["travel"])


@router.post("/plan", response_model=TravelAssistantResponse)
async def plan_travel(request: TravelRequest):
    initial_state = {
        "user_input": request.message,
        "num_days_override": request.num_days,
        "destination": None,
        "num_days": None,
        "travel_start_date": None,
        "weather_data": None,
        "clothing_suggestions": None,
        "itinerary": None,
        "needs_clarification": False,
        "clarification_question": None,
        "error": None,
    }

    try:
        result = await travel_graph.ainvoke(initial_state)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if result.get("needs_clarification"):
        return TravelAssistantResponse(
            needs_clarification=True,
            clarification_question=result["clarification_question"],
        )

    weather_forecast = [DailyWeather(**w) for w in result["weather_data"]]

    return TravelAssistantResponse(
        destination=result["destination"],
        num_days=result["num_days"],
        weather_forecast=weather_forecast,
        clothing_suggestions=result["clothing_suggestions"],
        itinerary=result["itinerary"],
    )
