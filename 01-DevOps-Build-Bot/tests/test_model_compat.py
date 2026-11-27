import json

from app.models import BuildRequest


def test_old_persisted_record_can_load_without_abort_requested():
    """Records written before abort_requested / artifact_urls were added must
    still deserialise correctly.  The fields have dataclass defaults so
    BuildRequest(**old_dict) must succeed and return the expected defaults."""
    data = {
        'request_id': 'BB-OLD', 'repository': 'https://github.com/a/b', 'branch': 'main',
        'job': 'job', 'definition_id': 'demo', 'artifacts': [], 'scenario': 'SUCCESS',
        'parameters': {}, 'queue_url': None, 'queue_id': None, 'build_number': 1,
        'build_url': None, 'status': 'SUCCESS', 'created_at': 1.0, 'started_at': 2.0,
        'finished_at': 3.0, 'failure_tail': [], 'live_tail': [], 'aborter': None,
        'triggered_by': 'developer', 'notification_status': [], 'artifact_paths': [], 'error': None,
    }
    # Intentionally omits abort_requested and artifact_urls (added in later releases)
    obj = BuildRequest(**json.loads(json.dumps(data)))
    assert obj.abort_requested is False
    assert obj.artifact_urls == []


def test_old_persisted_record_without_artifact_urls_loads_correctly():
    """Explicit check: a record that has abort_requested but no artifact_urls
    (the intermediate schema) also loads without error."""
    data = {
        'request_id': 'BB-MID', 'repository': 'https://github.com/a/b', 'branch': 'main',
        'job': 'job', 'definition_id': 'demo', 'artifacts': [], 'scenario': 'SUCCESS',
        'parameters': {}, 'queue_url': None, 'queue_id': None, 'build_number': 2,
        'build_url': None, 'status': 'SUCCESS', 'created_at': 1.0, 'started_at': 2.0,
        'finished_at': 3.0, 'failure_tail': [], 'live_tail': [], 'aborter': None,
        'abort_requested': False,
        'triggered_by': 'developer', 'notification_status': [], 'artifact_paths': [], 'error': None,
    }
    obj = BuildRequest(**json.loads(json.dumps(data)))
    assert obj.artifact_urls == []
    assert obj.abort_requested is False
