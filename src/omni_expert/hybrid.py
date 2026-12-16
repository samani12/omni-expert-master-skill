"""Hybrid model selection with per-domain routing and safe provider failover."""
from __future__ import annotations
import os
import httpx
from .providers import (
    AnthropicProvider, GeminiProvider, OpenAICompatibleProvider,
    ModelProvider, ProviderError,
)

PROVIDER_NAMES = ("openai", "anthropic", "gemini")

def _configured_providers() -> dict[str, ModelProvider]:
    providers: dict[str, ModelProvider] = {}
    configs = {
        "openai": ("OMNI_OPENAI_API_KEY", "OMNI_OPENAI_MODEL"),
        "anthropic": ("OMNI_ANTHROPIC_API_KEY", "OMNI_ANTHROPIC_MODEL"),
        "gemini": ("OMNI_GEMINI_API_KEY", "OMNI_GEMINI_MODEL"),
    }
    for name, (key_var, model_var) in configs.items():
        key, model = os.getenv(key_var, ""), os.getenv(model_var, "")
        if key and model:
            if name == "openai":
                providers[name] = OpenAICompatibleProvider(key, model)
            elif name == "anthropic":
                providers[name] = AnthropicProvider(key, model)
            else:
                providers[name] = GeminiProvider(key, model)

    compatible_key = os.getenv("OMNI_COMPAT_API_KEY", "")
    compatible_model = os.getenv("OMNI_COMPAT_MODEL", "")
    compatible_url = os.getenv("OMNI_COMPAT_BASE_URL", "")
    if compatible_key and compatible_model and compatible_url:
        providers["openai_compatible"] = OpenAICompatibleProvider(
            compatible_key, compatible_model, compatible_url
        )

    # Backward-compatible single-provider configuration.
    if not providers:
        name = os.getenv("OMNI_PROVIDER", "openai").lower()
        key, model = os.getenv("OMNI_API_KEY", ""), os.getenv("OMNI_MODEL", "")
        if not key or not model:
            raise ProviderError(
                "Configure at least one provider using OMNI_OPENAI_*, "
                "OMNI_ANTHROPIC_*, OMNI_GEMINI_* or legacy OMNI_API_KEY/OMNI_MODEL."
            )
        if name == "openai":
            providers[name] = OpenAICompatibleProvider(key, model)
        elif name == "anthropic":
            providers[name] = AnthropicProvider(key, model)
        elif name == "gemini":
            providers[name] = GeminiProvider(key, model)
        elif name == "openai_compatible":
            base_url = os.getenv("OMNI_BASE_URL", "")
            if not base_url:
                raise ProviderError("OMNI_BASE_URL is required for openai_compatible.")
            providers[name] = OpenAICompatibleProvider(key, model, base_url)
        else:
            raise ProviderError(f"Unsupported OMNI_PROVIDER: {name}")
    return providers

class HybridProvider(ModelProvider):
    """Select a configured provider by task domain; fail over in a configured order."""

    def __init__(self, providers: dict[str, ModelProvider], default: str = "openai",
                 fallback_order: list[str] | None = None,
                 routes: dict[str, str] | None = None):
        if not providers:
            raise ProviderError("HybridProvider requires at least one configured provider.")
        self.providers = providers
        self.default = default if default in providers else next(iter(providers))
        self.fallback_order = fallback_order or ["openai", "anthropic", "gemini", "openai_compatible"]
        self.routes = routes or {}
        self.last_used: str | None = None
        self.last_errors: list[str] = []

    @classmethod
    def from_environment(cls) -> "HybridProvider":
        providers = _configured_providers()
        fallback = [p.strip().lower() for p in os.getenv(
            "OMNI_FALLBACK_ORDER", "openai,anthropic,gemini,openai_compatible"
        ).split(",") if p.strip()]
        route_keys = {
            "research": "OMNI_ROUTE_RESEARCH", "technical": "OMNI_ROUTE_TECHNICAL",
            "coding": "OMNI_ROUTE_CODING", "business": "OMNI_ROUTE_BUSINESS",
            "data": "OMNI_ROUTE_DATA", "osint": "OMNI_ROUTE_OSINT",
            "marketing": "OMNI_ROUTE_MARKETING", "automation": "OMNI_ROUTE_AUTOMATION",
            "general": "OMNI_ROUTE_DEFAULT",
        }
        routes = {domain: os.getenv(var, "").strip().lower()
                  for domain, var in route_keys.items() if os.getenv(var, "").strip()}
        default = os.getenv("OMNI_ROUTE_DEFAULT", "openai").lower()
        return cls(providers, default=default, fallback_order=fallback, routes=routes)

    @staticmethod
    def domain_for_specialist(specialist: str) -> str:
        name = specialist.casefold()
        if "research" in name or "intelligence" in name:
            return "research"
        if "technical" in name or "field" in name or "safety" in name:
            return "technical"
        if "software" in name or "developer" in name:
            return "coding"
        if "business" in name or "strategist" in name:
            return "business"
        if "data" in name:
            return "data"
        if "osint" in name:
            return "osint"
        if "marketing" in name:
            return "marketing"
        if "automation" in name:
            return "automation"
        return "general"

    async def complete_for(self, specialist: str, system: str,
                           messages: list[dict[str, str]],
                           exclude: str | None = None) -> str:
        domain = self.domain_for_specialist(specialist)
        preferred = self.routes.get(domain, self.default)
        order = [preferred] + [p for p in self.fallback_order if p != preferred]
        order = [p for p in order if p in self.providers and p != exclude]
        if not order and exclude in self.providers:
            order = [p for p in self.providers if p != exclude]
        if not order:
            raise ProviderError("No configured provider is available for this request.")
        self.last_errors = []
        for name in order:
            try:
                result = await self.providers[name].complete(system, messages)
                self.last_used = name
                return result
            except (ProviderError, httpx.HTTPError) as exc:
                # Network failures must trigger the same bounded fallback as API errors.
                self.last_errors.append(f"{name}: {type(exc).__name__}: {str(exc)[:300]}")
        raise ProviderError("All configured model providers failed: " + " | ".join(self.last_errors))

    async def complete(self, system: str, messages: list[dict[str, str]]) -> str:
        return await self.complete_for("Generalist Orchestrator", system, messages)

def build_hybrid_provider() -> HybridProvider:
    return HybridProvider.from_environment()
