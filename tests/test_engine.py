import asyncio
from omni_expert.engine import OmniEngine
from omni_expert.memory import ConversationMemory

class FakeProvider:
    async def complete(self, system, messages):
        assert "Lead specialist" in system
        return "Verified test response"

def test_engine_routes_and_persists(tmp_path):
    engine = OmniEngine(provider=FakeProvider(), memory=ConversationMemory(str(tmp_path / "memory.sqlite3")))
    result = asyncio.run(engine.run("Diagnose my HVAC air conditioner", "test-session"))
    assert result["lead_specialist"] == "Field Technical Specialist"
    assert result["answer"] == "Verified test response"
    assert len(engine.memory.history("test-session")) == 2
