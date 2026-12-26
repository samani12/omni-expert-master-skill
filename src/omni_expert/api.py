"""HTTP API for the OMNI EXPERT agent."""
import os
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .engine import OmniEngine
from .providers import ProviderError
from fastapi.responses import FileResponse
from pathlib import Path
from .agency import router as agency_router

load_dotenv()
app = FastAPI(title="OMNI EXPERT API", version="0.4.0",
              description="OMNI EXPERT multi-agent platform and M3ALEM-PRO AI Agency")
app.include_router(agency_router)

@app.get("/agency-ui", include_in_schema=False)
async def agency_ui():
    page = Path(__file__).resolve().parents[2] / "dashboard" / "agency.html"
    if not page.exists():
        raise HTTPException(status_code=404, detail="Agency dashboard file is missing")
    return FileResponse(page, media_type="text/html")
_engine = None

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=30000)
    conversation_id: str | None = Field(default=None, max_length=100)

def get_engine():
    global _engine
    if _engine is None:
        _engine = OmniEngine()
    return _engine

def authorize(authorization: str | None):
    expected = os.getenv("OMNI_HOST_API_KEY", "")
    if not expected:
        raise HTTPException(status_code=503, detail="Set OMNI_HOST_API_KEY before using the chat endpoint.")
    if authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Invalid API key")

@app.get("/health")
async def health():
    return {"status": "ok", "service": "omni-expert", "version": "0.2.0"}

@app.post("/v1/chat")
async def chat(request: ChatRequest, authorization: str | None = Header(default=None)):
    authorize(authorization)
    try:
        return await get_engine().run(request.message, request.conversation_id or str(uuid4()))
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
