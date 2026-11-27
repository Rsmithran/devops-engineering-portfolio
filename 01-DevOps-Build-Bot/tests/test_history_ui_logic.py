from pathlib import Path
import time
from app.models import BuildRequest
from app.storage import Store

def test_terminal_requests_are_not_active(tmp_path):
    store=Store(tmp_path/"s.db")
    store.save(BuildRequest("BB-A","https://github.com/a/b","main","job","d",status="SUCCESS",build_number=1,created_at=time.time(),finished_at=time.time()))
    store.save(BuildRequest("BB-B","https://github.com/a/b","main","job","d",status="ABORTED",build_number=2,created_at=time.time(),finished_at=time.time()))
    assert store.active() == []
    assert [x.status for x in store.terminal()] == ["ABORTED","SUCCESS"]
