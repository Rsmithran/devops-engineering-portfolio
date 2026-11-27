import requests

from app.notifications.service import google_chat


def test_google_chat_posts_expected_payload(monkeypatch):
    calls = []

    class Response:
        status_code = 200
        text = 'ok'
        def raise_for_status(self):
            pass

    def fake_post(url, **kwargs):
        calls.append((url, kwargs))
        return Response()

    monkeypatch.setattr(requests, 'post', fake_post)
    result = google_chat('https://chat.example/webhook', 'hello', retries=0)

    assert result['ok'] is True
    assert result['status_code'] == 200
    assert calls[0][1]['json'] == {'text': 'hello'}
    assert calls[0][1]['headers']['Content-Type'].startswith('application/json')



def test_email_uses_starttls_and_auth(monkeypatch):
    calls = []
    class FakeSMTP:
        def __init__(self, host, port, timeout): calls.append((host, port, timeout))
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def ehlo(self): calls.append("ehlo")
        def starttls(self): calls.append("starttls")
        def login(self, username, password): calls.append(("login", username, password))
        def send_message(self, msg): calls.append(("send", msg["Subject"]))
    monkeypatch.setattr("app.notifications.service.smtplib.SMTP", FakeSMTP)
    from app.notifications.service import email
    email("email-smtp.us-east-1.amazonaws.com", 587, "from@example.com", "to@example.com", "sub", "body", retries=0, username="smtp-user", password="smtp-pass", starttls=True, ssl=False)
    assert "starttls" in calls
    assert ("login", "smtp-user", "smtp-pass") in calls
    assert ("send", "sub") in calls
