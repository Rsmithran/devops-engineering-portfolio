from __future__ import annotations

import smtplib
import time
from email.message import EmailMessage

import requests


class GoogleChatError(RuntimeError):
    pass


def google_chat(webhook, text, timeout=10, retries=2):
    """Send a Google Chat incoming-webhook message and return HTTP details.

    Retries transient 429/5xx responses once per retry slot. The webhook URL is
    never included in the returned diagnostic.
    """
    if not webhook:
        raise ValueError("Google Chat webhook URL is empty")
    last = None
    for attempt in range(retries + 1):
        try:
            response = requests.post(
                webhook,
                json={"text": text},
                headers={"Content-Type": "application/json; charset=UTF-8"},
                timeout=timeout,
            )
            if response.status_code in {429, 500, 502, 503, 504} and attempt < retries:
                last = response
                time.sleep(1 + attempt)
                continue
            if not (200 <= response.status_code < 300):
                body = (response.text or "").replace("\n", " ")[:500]
                raise GoogleChatError(f"HTTP {response.status_code}: {body}")
            return {
                "ok": True,
                "status_code": response.status_code,
                "body": response.text[:500],
            }
        except requests.RequestException as exc:
            last = exc
            if attempt < retries:
                time.sleep(1 + attempt)
                continue
            raise
    if isinstance(last, requests.Response):
        last.raise_for_status()
    raise RuntimeError("Google Chat request failed")


def test_google_chat(webhook, timeout=10):
    """Send a safe diagnostic message to the configured Google Chat webhook."""
    result = google_chat(webhook, "🤖 BuildBot diagnostic: Google Chat webhook is reachable.", timeout=timeout)
    return result


def email(host, port, sender, to, subject, text, timeout=15, username="", password="", starttls=None, ssl=None, retries=2):
    """Send SMTP mail with TLS/auth support for local SMTP and AWS SES."""
    if not host or not to:
        raise ValueError("SMTP host and EMAIL_TO are required")
    if starttls is None:
        starttls = int(port) == 587
    if ssl is None:
        ssl = int(port) == 465
    if starttls and ssl:
        raise ValueError("SMTP_STARTTLS and SMTP_SSL cannot both be enabled")
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    last = None
    for attempt in range(retries + 1):
        try:
            smtp = smtplib.SMTP_SSL(host, port, timeout=timeout) if ssl else smtplib.SMTP(host, port, timeout=timeout)
            with smtp as server:
                server.ehlo()
                if starttls:
                    server.starttls()
                    server.ehlo()
                if username:
                    if not password:
                        raise ValueError("SMTP_PASSWORD is required when SMTP_USERNAME is configured")
                    server.login(username, password)
                elif host.endswith("amazonaws.com") and int(port) in {587, 2587, 465}:
                    raise ValueError("AWS SES SMTP requires SMTP_USERNAME and SMTP_PASSWORD")
                server.send_message(msg)
            return
        except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, TimeoutError, OSError) as exc:
            last = exc
            if attempt < retries:
                time.sleep(1 + attempt)
                continue
            raise
        except smtplib.SMTPException:
            raise
    if last:
        raise last


def test_email(settings):
    email(
        settings.smtp_host, settings.smtp_port, settings.email_from, settings.email_to,
        "BuildBot diagnostic: email notification test",
        "BuildBot SMTP diagnostic succeeded. This confirms the configured SMTP transport, TLS and authentication path.",
        username=settings.smtp_username, password=settings.smtp_password,
        starttls=settings.smtp_starttls, ssl=settings.smtp_ssl,
    )


def dispatch(settings, subject, text):
    result = []
    if settings.google_chat_enabled and settings.google_chat_webhook_url:
        try:
            info = google_chat(settings.google_chat_webhook_url, text)
            result.append(f"Google Chat: SENT (HTTP {info['status_code']})")
        except Exception as e:
            result.append(f'Google Chat: FAILED ({type(e).__name__}: {str(e)[:180]})')
    elif settings.google_chat_enabled:
        result.append('Google Chat: FAILED (webhook URL is empty)')
    if settings.email_enabled and settings.email_to:
        try:
            email(
                settings.smtp_host, settings.smtp_port, settings.email_from, settings.email_to, subject, text,
                username=settings.smtp_username, password=settings.smtp_password,
                starttls=settings.smtp_starttls, ssl=settings.smtp_ssl,
            )
            result.append('Email: SENT')
        except Exception as e:
            result.append(f'Email: FAILED ({type(e).__name__}: {str(e)[:120]})')
    return result
