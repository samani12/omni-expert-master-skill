from omni_expert.memory import ConversationMemory

def test_memory_roundtrip_and_limit(tmp_path):
    memory = ConversationMemory(str(tmp_path / "memory.sqlite3"))
    memory.add("c1", "user", "hello")
    memory.add("c1", "assistant", "hi")
    memory.add("c2", "user", "separate")
    assert memory.history("c1") == [
        {"role": "user", "content": "hello"},
        {"role": "assistant", "content": "hi"},
    ]
    assert memory.history("c1", limit=1) == [{"role": "assistant", "content": "hi"}]
