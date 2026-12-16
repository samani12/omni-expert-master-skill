import pytest
from omni_expert.engine import OmniEngine
from omni_expert.memory import ConversationMemory

class FakeProvider:
    async def complete(self, system, messages):
        assert "Lead specialist" in system
        return "Verified test response"

@pytest.mark.asyncio
async def test_engine_routes_and_persists():
    engine = OmniEngine(provider=FakeProvider(), memory=ConversationMemory(":memory:"))
    result = await engine.run("Diagnose my HVAC air conditioner", "test-session")
    assert result["lead_specialist"] == "Field Technical Specialist"
    assert result["answer"] == "Verified test response"
    assert len(engine.memory.history("test-session")) == 2
