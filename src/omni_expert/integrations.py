"""Optional business-channel adapters for Google Business, Meta, Instagram and WhatsApp.

All credentials are read from environment variables. No tokens are stored in source control.
Write operations require X-Omni-Approval: APPROVE. WhatsApp auto-replies are disabled by default.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any

import httpx
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse

router = APIRouter()
_chat_handler = None


def configure_chat_handler(handler):
    global _chat_handler
    _chat_handler = handler


def _authorized(value: str | None):
    expected = os.getenv("OMNI_HOST_API_KEY", "")
    if not expected:
        raise HTTPException(503, "OMNI_HOST_API_KEY is not configured")
    if value != f"Bearer {expected}":
        raise HTTPException(401, "Invalid API key")


def _approval(value: str | None):
    if value != "APPROVE":
        raise HTTPException(428, "Explicit approval required: send X-Omni-Approval: APPROVE")


def _meta_token() -> str:
    token = os.getenv("META_ACCESS_TOKEN", "")
    if not token:
        raise HTTPException(503, "Meta connection not configured")
    return token


async def _google_access_token() -> str:
    refresh = os.getenv("GOOGLE_REFRESH_TOKEN", "")
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not all((refresh, client_id, client_secret)):
        raise HTTPException(503, "Google Business OAuth credentials are not configured")
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            "https://oauth2.googleapis.com/token",
            data={"client_id": client_id, "client_secret": client_secret,
                  "refresh_token": refresh, "grant_type": "refresh_token"},
        )
    if response.is_error:
        raise HTTPException(502, "Google OAuth token refresh failed")
    return response.json()["access_token"]


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(DASHBOARD_HTML)


@router.get("/v1/integrations/status")
async def integration_status(authorization: str | None = Header(default=None)):
    _authorized(authorization)
    return {
        "google_business": bool(os.getenv("GOOGLE_REFRESH_TOKEN") and os.getenv("GOOGLE_BUSINESS_LOCATION")),
        "meta_ads": bool(os.getenv("META_ACCESS_TOKEN") and os.getenv("META_AD_ACCOUNT_ID")),
        "instagram": bool(os.getenv("META_ACCESS_TOKEN") and os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID")),
        "whatsapp": bool(os.getenv("WHATSAPP_ACCESS_TOKEN") and os.getenv("WHATSAPP_PHONE_NUMBER_ID")),
        "whatsapp_auto_reply": os.getenv("WHATSAPP_AUTO_REPLY", "false").lower() == "true",
        "notes": {
            "google_business": "Google Business Profile API OAuth",
            "meta_ads": "Meta Marketing API read access",
            "instagram": "Instagram Graph API for a professional account",
            "whatsapp": "WhatsApp Cloud API webhook and messaging",
        },
    }


@router.get("/v1/integrations/meta/campaigns")
async def meta_campaigns(authorization: str | None = Header(default=None)):
    _authorized(authorization)
    token = _meta_token()
    account = os.getenv("META_AD_ACCOUNT_ID", "")
    if not account:
        raise HTTPException(503, "META_AD_ACCOUNT_ID is not configured")
    version = os.getenv("META_GRAPH_VERSION", "v23.0")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"https://graph.facebook.com/{version}/{account}/campaigns",
            params={"fields": "id,name,status,effective_status,objective,daily_budget,lifetime_budget",
                    "access_token": token, "limit": 100},
        )
    if response.is_error:
        raise HTTPException(502, f"Meta API error ({response.status_code})")
    return response.json()


@router.get("/v1/integrations/instagram/profile")
async def instagram_profile(authorization: str | None = Header(default=None)):
    _authorized(authorization)
    token = _meta_token()
    account = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")
    if not account:
        raise HTTPException(503, "INSTAGRAM_BUSINESS_ACCOUNT_ID is not configured")
    version = os.getenv("META_GRAPH_VERSION", "v23.0")
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"https://graph.facebook.com/{version}/{account}",
            params={"fields": "id,username,name,followers_count,follows_count,media_count",
                    "access_token": token},
        )
    if response.is_error:
        raise HTTPException(502, f"Instagram Graph API error ({response.status_code})")
    return response.json()


@router.get("/v1/integrations/google-business/reviews")
async def google_business_reviews(authorization: str | None = Header(default=None)):
    _authorized(authorization)
    location = os.getenv("GOOGLE_BUSINESS_LOCATION", "")
    if not location:
        raise HTTPException(503, "GOOGLE_BUSINESS_LOCATION is not configured")
    token = await _google_access_token()
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            f"https://mybusiness.googleapis.com/v4/{location}/reviews",
            headers={"Authorization": f"Bearer {token}"},
            params={"pageSize": 50, "orderBy": "updateTime desc"},
        )
    if response.is_error:
        raise HTTPException(502, f"Google Business API error ({response.status_code})")
    return response.json()


@router.post("/v1/integrations/google-business/posts")
async def create_google_business_post(
    payload: dict[str, Any],
    authorization: str | None = Header(default=None),
    approval: str | None = Header(default=None, alias="X-Omni-Approval"),
):
    _authorized(authorization)
    _approval(approval)
    location = os.getenv("GOOGLE_BUSINESS_LOCATION", "")
    if not location:
        raise HTTPException(503, "GOOGLE_BUSINESS_LOCATION is not configured")
    token = await _google_access_token()
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"https://mybusiness.googleapis.com/v4/{location}/localPosts",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
    if response.is_error:
        raise HTTPException(502, f"Google Business publish failed ({response.status_code})")
    return response.json()


@router.get("/webhooks/whatsapp")
async def verify_whatsapp_webhook(
    hub_mode: str | None = None,
    hub_verify_token: str | None = None,
    hub_challenge: str | None = None,
):
    expected = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
    if hub_mode == "subscribe" and expected and hmac.compare_digest(hub_verify_token or "", expected):
        return PlainTextResponse(hub_challenge or "")
    raise HTTPException(403, "WhatsApp webhook verification failed")


@router.post("/webhooks/whatsapp")
async def receive_whatsapp_webhook(request: Request):
    body = await request.body()
    secret = os.getenv("META_APP_SECRET", "")
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not secret:
        raise HTTPException(503, "META_APP_SECRET is required to verify webhook signatures")
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(401, "Invalid webhook signature")
    data = await request.json()
    if os.getenv("WHATSAPP_AUTO_REPLY", "false").lower() != "true" or _chat_handler is None:
        return {"received": True, "auto_reply": False}
    token = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    if not token or not phone_id:
        return {"received": True, "auto_reply": False, "reason": "WhatsApp credentials missing"}
    sent = 0
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for message in value.get("messages", []):
                if message.get("type") != "text":
                    continue
                sender = message.get("from", "")
                text = message.get("text", {}).get("body", "").strip()
                if not sender or not text:
                    continue
                result = await _chat_handler(text, f"whatsapp:{sender}")
                answer = result.get("answer", "")
                if not answer:
                    continue
                async with httpx.AsyncClient(timeout=20) as client:
                    response = await client.post(
                        f"https://graph.facebook.com/{os.getenv('META_GRAPH_VERSION', 'v23.0')}/{phone_id}/messages",
                        headers={"Authorization": f"Bearer {token}"},
                        json={"messaging_product": "whatsapp", "to": sender, "type": "text",
                              "text": {"body": answer[:4000]}},
                    )
                if not response.is_error:
                    sent += 1
    return {"received": True, "auto_reply": True, "replies_sent": sent}


DASHBOARD_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OMNI EXPERT</title><style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#0b1220;color:#edf2ff}
body{margin:0;padding:22px;max-width:980px;margin:auto}.top{display:flex;justify-content:space-between;align-items:center;gap:12px}
h1{letter-spacing:.08em}small,.muted{color:#9ba9c4}.panel{background:#131e31;border:1px solid #293954;border-radius:16px;padding:16px;margin:14px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px}.item{background:#0e1829;border-radius:12px;padding:12px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#e0a64b;margin-right:7px}.on{background:#40c98b}
input,textarea,button{font:inherit;border-radius:10px;border:1px solid #344866;padding:12px;background:#0b1628;color:#fff;width:100%;box-sizing:border-box}
button{background:#365edb;border:0;cursor:pointer;font-weight:650;margin-top:8px}.chatlog{white-space:pre-wrap;line-height:1.5;max-height:420px;overflow:auto}
</style></head><body>
<div class="top"><div><small>UNIFIED MULTI-AGENT PLATFORM</small><h1>🧠 OMNI EXPERT</h1></div><small>Mobile-ready control panel</small></div>
<section class="panel"><h3>Connect your workspace</h3><input id="key" type="password" placeholder="OMNI API key"><button onclick="saveKey()">Save secure session key</button><p class="muted">The key stays in this browser's local storage only.</p></section>
<section class="panel"><h3>Connected channels</h3><div id="status" class="grid">Enter your API key to check status.</div><button onclick="loadStatus()">Refresh connections</button></section>
<section class="panel"><h3>Ask OMNI EXPERT</h3><div id="log" class="chatlog"></div><textarea id="msg" rows="4" placeholder="Ask in Darija, Arabic, French or English..."></textarea><button onclick="send()">Send to OMNI</button></section>
<script>
const keyEl=document.getElementById('key');keyEl.value=localStorage.getItem('omni_key')||'';
function saveKey(){localStorage.setItem('omni_key',keyEl.value);loadStatus()}
async function api(path,opts={}){return fetch(path,{...opts,headers:{'Authorization':'Bearer '+localStorage.getItem('omni_key'),'Content-Type':'application/json',...(opts.headers||{})}})}
async function loadStatus(){try{const r=await api('/v1/integrations/status');if(!r.ok)throw Error(await r.text());const d=await r.json();document.getElementById('status').innerHTML='';for(const [k,v] of Object.entries(d)){if(typeof v!=='boolean')continue;const el=document.createElement('div');el.className='item';const dot=document.createElement('span');dot.className='dot '+(v?'on':'');el.append(dot,document.createTextNode(k.replaceAll('_',' ') + ': '+(v?'Ready':'Not configured')));document.getElementById('status').append(el)}}catch(e){document.getElementById('status').textContent='Connection check failed: '+e.message}}
async function send(){const box=document.getElementById('msg'),log=document.getElementById('log'),message=box.value.trim();if(!message)return;log.textContent+='\\nYou: '+message+'\\nOMNI: thinking...\\n';box.value='';try{const r=await api('/v1/chat',{method:'POST',body:JSON.stringify({message})});const d=await r.json();log.textContent=log.textContent.replace('OMNI: thinking...','OMNI: '+(d.answer||JSON.stringify(d)));}catch(e){log.textContent+='Error: '+e.message+'\\n'}log.scrollTop=log.scrollHeight}
</script></body></html>"""
