from __future__ import annotations

from dotenv import load_dotenv
from fastapi import FastAPI

from presentation.api import router

load_dotenv()

app = FastAPI(title="Product normalize API", version="0.1.0")
app.include_router(router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
