from app.jenkins.client import JenkinsClient


def test_job_path_for_simple_job():
    assert JenkinsClient.job_path("BuildBot-Demo-Hotfix") == "/job/BuildBot-Demo-Hotfix"


def test_job_path_for_foldered_job():
    assert JenkinsClient.job_path("BuildBot/Demo/Hotfix") == "/job/BuildBot/job/Demo/job/Hotfix"


def test_history_uses_valid_limit_query():
    client = JenkinsClient("http://localhost:8080", "u", "t")
    calls = []

    class Response:
        ok = True
        def raise_for_status(self):
            pass
        def json(self):
            return {"builds": []}

    def fake_request(method, path, **kwargs):
        calls.append(path)
        return Response()

    client._request = fake_request
    assert client.history("BuildBot-Demo-Hotfix", 7) == []
    assert calls == [
        "/job/BuildBot-Demo-Hotfix/api/json?tree=builds[number,result,building,url,timestamp,duration]{0,7}"
    ]
