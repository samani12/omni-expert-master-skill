import asyncio

import httpx
import pytest

from omni_expert.hybrid import HybridProvider
from omni_expert.providers import ProviderError


class StubProvider:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = 0

    async def complete(self, system, messages):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def test_routes_to_domain_preference():
    openai = StubProvider("openai answer")
    claude = StubProvider("claude answer")
    provider = HybridProvider(
        {"openai": openai, "anthropic": claude},
        default="openai",
        routes={"research": "anthropic"},
    )
    answer = asyncio.run(provider.complete_for("Research Analyst", "system", []))
    assert answer == "claude answer"
    assert provider.last_used == "anthropic"
    assert openai.calls == 0


@pytest.mark.parametrize(
    "failure",
    [
        ProviderError("provider unavailable"),
        httpx.ConnectError("connection refused"),
        httpx.ReadTimeout("request timed out"),
    ],
)
def test_fails_over_on_provider_and_network_errors(failure):
    primary = StubProvider(error=failure)
    fallback = StubProvider("fallback answer")
    provider = HybridProvider(
        {"openai": primary, "anthropic": fallback},
        default="openai",
        fallback_order=["openai", "anthropic"],
    )
    answer = asyncio.run(provider.complete_for("Generalist", "system", []))
    assert answer == "fallback answer"
    assert primary.calls == 1
    assert fallback.calls == 1
    assert provider.last_used == "anthropic"


def test_reports_all_failures_without_claiming_success():
    provider = HybridProvider(
        {"openai": StubProvider(error=ProviderError("bad key"))},
        default="openai",
    )
    with pytest.raises(ProviderError, match="All configured model providers failed"):
        asyncio.run(provider.complete_for("Generalist", "system", []))
