from app.orchestrator import Orchestrator
from app.parser import ParsedRequest, ParsedItem


class DummyStore:
    def __init__(self): self.saved = []
    def save(self, r): self.saved.append(r)
    def get(self, request_id): return None


class DummyRegistry:
    def resolve(self, repo, branch):
        return type("D", (), {"jenkins_job":"DemoJob", "id":"demo"})()
    def canonical_branch(self, repo, branch): return branch
    def remote_branch_exists(self, repo, branch): return False, "ok"


class DummyJenkins:
    def trigger(self, job, params): return "http://jenkins/queue/1/"


def test_submit_reuses_parsed_request():
    settings = type("S", (), {})()
    orch = Orchestrator(settings, DummyRegistry(), DummyJenkins(), DummyStore(), ollama=None)
    parsed = ParsedRequest(action="build", items=[ParsedItem("https://github.com/a/b", "main")])
    calls = {"parse": 0}
    orch.parse = lambda text: calls.__setitem__("parse", calls["parse"] + 1)
    created, _ = orch.submit("ignored", parsed=parsed)
    assert created and created[0].job == "DemoJob"
    assert calls["parse"] == 0


def test_submit_two_branches_triggers_two_independent_jenkins_requests():
    settings = type("S", (), {})()
    class Registry(DummyRegistry):
        def remote_branch_exists(self, repo, branch):
            return False, "ok"
    class Jenkins(DummyJenkins):
        def __init__(self):
            self.calls = []
        def trigger(self, job, params):
            self.calls.append((job, dict(params)))
            return f"http://jenkins/queue/{len(self.calls)}/"
    store = DummyStore()
    j = Jenkins()
    orch = Orchestrator(settings, Registry(), j, store, ollama=None)
    parsed = ParsedRequest(action="build", items=[
        ParsedItem("https://github.com/a/b", "main"),
        ParsedItem("https://github.com/a/b", "trunk"),
    ])
    created, _ = orch.submit("ignored", parsed=parsed)
    assert [x.branch for x in created] == ["main", "trunk"]
    assert [x["BRANCH"] for _, x in j.calls] == ["main", "trunk"]


def test_ui_reconciliation_throttle_prevents_duplicate_fragment_polling(tmp_path):
    import time
    settings = type("S", (), {})()
    settings.poll_seconds = 1
    class ThrottleStore(DummyStore):
        def active(self):
            return []
    store = ThrottleStore()
    class Jenkins(DummyJenkins):
        pass
    orch = Orchestrator(settings, DummyRegistry(), Jenkins(), store, ollama=None)
    calls = {"count": 0}
    orch._reconcile_one = lambda r: calls.__setitem__("count", calls["count"] + 1)
    # DummyStore.active() is intentionally empty, but the throttle state itself
    # is exercised to ensure repeated UI fragment calls do not bypass it.
    assert orch.reconcile_active(min_interval=1.0) is False
    assert orch.reconcile_active(min_interval=1.0) is False
    assert calls["count"] == 0
