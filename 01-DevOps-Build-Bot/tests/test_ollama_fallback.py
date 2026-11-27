from app.orchestrator import Orchestrator


class FakeAI:
    def extract(self, text):
        return {"action": "build", "items": [{"repo": "https://github.com/a/b", "branch": "main", "artifacts": []}]}


def test_ollama_is_used_for_ambiguous_build_language():
    orch = Orchestrator(None, None, None, None, FakeAI())
    parsed = orch.parse("please prepare the latest build from the payments repository on main")
    assert parsed.items[0].repo == "https://github.com/a/b"
    assert parsed.items[0].branch == "main"
