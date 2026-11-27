import time
from pathlib import Path

from app.models import BuildRequest
from app.storage import Store


def make_request(rid, status, finished_at=None):
    return BuildRequest(
        request_id=rid,
        repository='https://github.com/a/b',
        branch='main',
        job='job',
        definition_id='demo',
        status=status,
        created_at=time.time() - 10,
        started_at=time.time() - 8 if status != 'QUEUED' else None,
        finished_at=finished_at,
    )


def test_live_recent_keeps_active_and_recent_terminal(tmp_path: Path):
    store = Store(tmp_path / 'state.db')
    store.save(make_request('BB-A', 'RUNNING'))
    store.save(make_request('BB-B', 'SUCCESS', time.time() - 30))
    store.save(make_request('BB-C', 'SUCCESS', time.time() - 300))

    items = store.live_recent(retention_seconds=120)
    ids = {x.request_id for x in items}
    assert 'BB-A' in ids
    assert 'BB-B' in ids
    assert 'BB-C' not in ids


def test_estimated_duration_uses_recent_terminal_builds(tmp_path: Path):
    store = Store(tmp_path / 'state.db')
    now = time.time()
    for idx, duration in enumerate((100, 80, 120), start=1):
        r = make_request(f'BB-E{idx}', 'SUCCESS', now - duration)
        r.started_at = now - duration
        r.finished_at = now
        store.save(r)
    assert 80 <= store.estimated_duration('job', 5) <= 120
