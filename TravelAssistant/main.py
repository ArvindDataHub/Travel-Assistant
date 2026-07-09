from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router

app = FastAPI(
    title="Travel Assistant API",
    description="Multi-agent AI travel assistant powered by Claude and LangGraph",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root():
    return {"message": "Travel Assistant API is running"}


if __name__ == "__main__":
    # import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
