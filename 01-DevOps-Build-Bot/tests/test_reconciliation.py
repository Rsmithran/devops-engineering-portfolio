import time
from pathlib import Path

from app.models import BuildRequest
from app.orchestrator import Orchestrator
from app.storage import Store


class FakeSettings:
    poll_seconds = 1
    artifact_root = Path('.')
    google_chat_enabled = False
    google_chat_webhook_url = ''
    email_enabled = False


class FakeRegistry:
    pass


class FakeJenkins:
    def __init__(self):
        self.found = {
            'number': 19,
            'url': 'http://jenkins/job/BuildBot-Demo-Hotfix/19/',
            'timestamp': int(time.time() * 1000),
            'building': False,
            'result': 'SUCCESS',
            'artifacts': [{'fileName': 'result.txt', 'relativePath': 'result.txt'}],
            'actions': [{'parameters': [
                {'name': 'GITHUB_URL', 'value': 'https://github.com/example-owner/BuildBot-Demo-Hotfix.git'},
                {'name': 'BRANCH', 'value': 'main'},
                {'name': 'SCENARIO', 'value': 'SUCCESS'},
            ]}],
        }

    def queue(self, url):
        # Simulate Jenkins having already removed the queue item.
        raise RuntimeError('HTTP 404 queue item not found')

    def find_matching_build(self, job, params, created_after=0.0):
        return self.found

    def build(self, job, number):
        return self.found

    def tail(self, job, number, lines=25):
        return ['Build complete']

    def artifact_entries(self, job, number):
        return [{'fileName': 'result.txt', 'relativePath': 'result.txt',
                 'url': 'http://jenkins/job/BuildBot-Demo-Hotfix/19/artifact/result.txt'}]

    def download_artifacts(self, job, number, entries):
        return [('result.txt', b'BuildBot demo success')]


def test_stale_queued_request_is_reconciled_to_completed_jenkins_build(tmp_path: Path):
    store = Store(tmp_path / 'state.db')
    created = time.time() - 20
    r = BuildRequest(
        request_id='BB-STALE19',
        repository='https://github.com/example-owner/BuildBot-Demo-Hotfix',
        branch='main',
        job='BuildBot-Demo-Hotfix',
        definition_id='demo-hotfix',
        parameters={
            'GITHUB_URL': 'https://github.com/example-owner/BuildBot-Demo-Hotfix.git',
            'BRANCH': 'main',
            'SCENARIO': 'SUCCESS',
        },
        status='QUEUED',
        queue_url='http://jenkins/queue/item/123/',
        created_at=created,
    )
    store.save(r)
    orch = Orchestrator(FakeSettings(), FakeRegistry(), FakeJenkins(), store)

    orch.reconcile_active()
    got = store.get('BB-STALE19')

    assert got.status == 'SUCCESS'
    assert got.build_number == 19
    assert got.artifact_urls
    assert any('result.txt' in x.get('name', '') for x in got.artifact_urls)

class MarkerSettings(FakeSettings):
    jenkins_running_grace_seconds = 60
    jenkins_success_marker = "Build succeeded."


def test_running_success_marker_cannot_remain_stale_forever(tmp_path: Path):
    store = Store(tmp_path / 'state.db')
    created = time.time() - 600
    r = BuildRequest(
        request_id='BB-STALE-RUNNING',
        repository='https://github.com/example-owner/BuildBot-Demo-Hotfix',
        branch='main',
        job='BuildBot-Demo-Hotfix',
        definition_id='demo-hotfix',
        scenario='SUCCESS',
        parameters={
            'GITHUB_URL': 'https://github.com/example-owner/BuildBot-Demo-Hotfix.git',
            'BRANCH': 'main',
            'SCENARIO': 'SUCCESS',
        },
        status='RUNNING',
        build_number=20,
        build_url='http://jenkins/job/BuildBot-Demo-Hotfix/20/',
        created_at=created,
        started_at=created,
    )
    store.save(r)

    class MarkerJenkins(FakeJenkins):
        def build(self, job, number):
            return {
                'number': number,
                'building': True,
                'result': None,
                'timestamp': int(created * 1000),
                'url': f'http://jenkins/job/{job}/{number}/',
                'artifacts': [{'fileName': 'result.txt', 'relativePath': 'result.txt'}],
            }

        def tail(self, job, number, lines=25):
            return ['dotnet build output', 'Build succeeded.', '0 Warning(s)', '0 Error(s)']

    orch = Orchestrator(MarkerSettings(), FakeRegistry(), MarkerJenkins(), store)
    orch.reconcile_active()
    got = store.get('BB-STALE-RUNNING')
    assert got.status == 'SUCCESS'
    assert got.abort_requested is False


def test_running_build_terminal_state_is_persisted_before_finalize(tmp_path: Path):
    store = Store(tmp_path / 'state.db')
    r = BuildRequest(
        request_id='BB-RUNNING-SUCCESS',
        repository='https://github.com/example-owner/BuildBot-Demo-Hotfix',
        branch='main',
        job='BuildBot-Demo-Hotfix',
        definition_id='demo-hotfix',
        scenario='SUCCESS',
        parameters={'GITHUB_URL': 'https://github.com/example-owner/BuildBot-Demo-Hotfix.git', 'BRANCH': 'main', 'SCENARIO': 'SUCCESS'},
        status='RUNNING', build_number=24, created_at=time.time() - 10, started_at=time.time() - 8,
    )
    store.save(r)

    class CompletedJenkins(FakeJenkins):
        def build(self, job, number):
            return {'number': number, 'building': False, 'result': 'SUCCESS', 'timestamp': int(time.time() * 1000),
                    'url': f'http://jenkins/job/{job}/{number}/', 'artifacts': []}

    orch = Orchestrator(FakeSettings(), FakeRegistry(), CompletedJenkins(), store)
    orch.reconcile_active()
    got = store.get('BB-RUNNING-SUCCESS')
    assert got.status == 'SUCCESS'
    assert got.finished_at is not None


def test_missing_correlation_parameter_is_not_a_match():
    from app.jenkins.client import JenkinsClient
    class Resp:
        def raise_for_status(self): pass
        def json(self):
            return {"builds": [{"number": 7, "timestamp": int(time.time()*1000), "actions": [{"parameters": [{"name": "BRANCH", "value": "main"}]}]}]}
    client = JenkinsClient('http://jenkins', '', '')
    client._request = lambda *a, **k: Resp()
    match = client.find_matching_build('job', {'GITHUB_URL':'https://github.com/a/b.git','BRANCH':'main','SCENARIO':'SUCCESS'}, time.time()-1)
    assert match is None
