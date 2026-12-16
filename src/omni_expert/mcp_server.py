"""MCP Streamable HTTP adapter for OMNI EXPERT.

Set OMNI_HOST_API_KEY in the hosting provider's secret manager.
"""
import os
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from .engine import OmniEngine

mcp = FastMCP("OMNI EXPERT", stateless_http=True)
_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = OmniEngine()
    return _engine


@mcp.tool()
async def omni_expert_chat(message: str, conversation_id: str = "default") -> dict:
    """Send a request to OMNI EXPERT and receive its specialist-routed answer."""
    if not message.strip():
        raise ValueError("message must not be empty")
    if len(message) > 30000:
        raise ValueError("message exceeds the 30000 character limit")
    return await get_engine().run(message, conversation_id[:100])


@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    return JSONResponse({"status": "ok", "service": "omni-expert-mcp"})


transport_security = TransportSecuritySettings(
    allowed_hosts=["*.hf.space", "*.hf.space:*", "localhost:*", "127.0.0.1:*"],
    allowed_origins=["*"],
)
_mcp_app = mcp.streamable_http_app(transport_security=transport_security)


class BearerAuthMiddleware:
    """Protect every MCP HTTP request without exposing the secret as a tool argument."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope.get("path", "").rstrip("/") == "/mcp":
            expected = os.getenv("OMNI_HOST_API_KEY", "")
            headers = dict(scope.get("headers", []))
            supplied = headers.get(b"authorization", b"").decode("latin-1")
            if not expected:
                response = JSONResponse(
                    {"detail": "Server is not configured: set OMNI_HOST_API_KEY"},
                    status_code=503,
                )
                await response(scope, receive, send)
                return
            if supplied != f"Bearer {expected}":
                response = JSONResponse({"detail": "Unauthorized"}, status_code=401)
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


app = BearerAuthMiddleware(_mcp_app)
