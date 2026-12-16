"""Minimal async adapters for major model-provider APIs."""
from __future__ import annotations
import os
import httpx

class ProviderError(RuntimeError):
    pass

class ModelProvider:
    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        raise NotImplementedError

class OpenAICompatibleProvider(ModelProvider):
    def __init__(self, api_key: str, model: str, base_url: str = "https://api.openai.com/v1"):
        self.api_key, self.model = api_key, model
        self.base_url = base_url.rstrip("/")

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        payload = {"model": self.model, "messages": [{"role": "system", "content": system}, *messages]}
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions", json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
        if response.is_error:
            raise ProviderError(f"Model provider returned HTTP {response.status_code}: {response.text[:500]}")
        data = response.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Unexpected OpenAI-compatible response format") from exc

class AnthropicProvider(ModelProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key, self.model = api_key, model

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        payload = {"model": self.model, "max_tokens": 4096, "system": system, "messages": messages}
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages", json=payload,
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
            )
        if response.is_error:
            raise ProviderError(f"Anthropic returned HTTP {response.status_code}: {response.text[:500]}")
        try:
            return "".join(part.get("text", "") for part in response.json()["content"] if part.get("type") == "text")
        except (KeyError, TypeError) as exc:
            raise ProviderError("Unexpected Anthropic response format") from exc

class GeminiProvider(ModelProvider):
    def __init__(self, api_key: str, model: str):
        self.api_key, self.model = api_key, model

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        contents = [{"role": "model" if m["role"] == "assistant" else "user",
                     "parts": [{"text": m["content"]}]} for m in messages]
        payload = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(url, params={"key": self.api_key}, json=payload)
        if response.is_error:
            raise ProviderError(f"Gemini returned HTTP {response.status_code}: {response.text[:500]}")
        try:
            return "".join(p.get("text", "") for p in response.json()["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("Unexpected Gemini response format") from exc

def build_provider() -> ModelProvider:
    name = os.getenv("OMNI_PROVIDER", "openai").lower()
    key = os.getenv("OMNI_API_KEY", "")
    model = os.getenv("OMNI_MODEL", "")
    if not key or not model:
        raise ProviderError("Set OMNI_API_KEY and OMNI_MODEL in your environment.")
    if name == "anthropic":
        return AnthropicProvider(key, model)
    if name == "gemini":
        return GeminiProvider(key, model)
    if name == "openai":
        return OpenAICompatibleProvider(key, model)
    if name == "openai_compatible":
        base_url = os.getenv("OMNI_BASE_URL", "")
        if not base_url:
            raise ProviderError("OMNI_BASE_URL is required for openai_compatible.")
        return OpenAICompatibleProvider(key, model, base_url)
    raise ProviderError(f"Unsupported OMNI_PROVIDER: {name}")
