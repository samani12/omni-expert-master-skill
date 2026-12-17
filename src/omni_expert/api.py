"""HTTP API for the OMNI EXPERT agent."""
import os
from uuid import uuid4
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from .engine import OmniEngine
from .providers import ProviderError
from .integrations import router as integrations_router, configure_chat_handler

load_dotenv()
app = FastAPI(title="OMNI EXPERT API", version="0.4.0",
              description="Multi-provider expert orchestration API with guarded business-channel integrations")
app.include_router(integrations_router)
_engine = None

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=30000)
    conversation_id: str | None = Field(default=None, max_length=100)

def get_engine():
    global _engine
    if _engine is None:
        _engine = OmniEngine()
    return _engine

async def _whatsapp_chat(message: str, conversation_id: str):
    return await get_engine().run(message, conversation_id)

configure_chat_handler(_whatsapp_chat)

def authorize(authorization: str | None):
    expected = os.getenv("OMNI_HOST_API_KEY", "")
    if not expected:
        raise HTTPException(status_code=503, detail="Set OMNI_HOST_API_KEY before using the chat endpoint.")
    if authorization != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Invalid API key")

@app.get("/health")
async def health():
    return {"status": "ok", "service": "omni-expert", "version": "0.4.0"}

@app.post("/v1/chat")
async def chat(request: ChatRequest, authorization: str | None = Header(default=None)):
    authorize(authorization)
    try:
        return await get_engine().run(request.message, request.conversation_id or str(uuid4()))
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
