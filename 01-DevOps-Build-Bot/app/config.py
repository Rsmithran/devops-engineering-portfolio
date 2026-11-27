from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    root: Path = ROOT
    jenkins_url: str = os.getenv("JENKINS_URL", "http://localhost:8080").rstrip("/")
    jenkins_username: str = os.getenv("JENKINS_USERNAME", "")
    jenkins_api_token: str = os.getenv("JENKINS_API_TOKEN", "")
    ollama_url: str = os.getenv("OLLAMA_URL", "").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "")
    ollama_verify_tls: bool = env_bool("OLLAMA_VERIFY_TLS", True)
    ollama_ca_bundle: str = os.getenv("OLLAMA_CA_BUNDLE", "")
    ollama_timeout: int = env_int("OLLAMA_TIMEOUT_SECONDS", 45)
    google_chat_enabled: bool = env_bool("GOOGLE_CHAT_ENABLED") or bool(os.getenv("GOOGLE_CHAT_WEBHOOK_URL", "").strip())
    google_chat_webhook_url: str = os.getenv("GOOGLE_CHAT_WEBHOOK_URL", "")
    email_enabled: bool = env_bool("EMAIL_ENABLED")
    smtp_host: str = os.getenv("SMTP_HOST", "127.0.0.1")
    smtp_port: int = env_int("SMTP_PORT", 1025)
    smtp_username: str = os.getenv("SMTP_USERNAME", "")
    smtp_password: str = os.getenv("SMTP_PASSWORD", "")
    smtp_starttls: bool = env_bool("SMTP_STARTTLS", os.getenv("SMTP_PORT", "1025") == "587")
    smtp_ssl: bool = env_bool("SMTP_SSL", os.getenv("SMTP_PORT", "1025") == "465")
    email_from: str = os.getenv("EMAIL_FROM", "buildbot@localhost")
    email_to: str = os.getenv("EMAIL_TO", "developer@localhost")
    poll_seconds: int = env_int("BUILD_POLL_SECONDS", 2)
    live_retention_seconds: int = env_int("LIVE_BUILD_RETENTION_SECONDS", 120)
    long_build_expected_seconds: int = env_int("BUILDBOT_LONG_BUILD_EXPECTED_SECONDS", 600)
    artifact_root: Path = ROOT / os.getenv("ARTIFACT_ROOT", "shared_builds")
    db_path: Path = ROOT / os.getenv("DB_PATH", "buildbot_state.db")
    definitions_file: Path = ROOT / "config" / "build_definitions.json"
    sftp_artifact_base: str = os.getenv("SFTP_ARTIFACT_BASE", "/artifacts/buildbot").rstrip("/")
    jenkins_running_grace_seconds: int = env_int("JENKINS_RUNNING_GRACE_SECONDS", 60)
    jenkins_success_marker: str = os.getenv("JENKINS_SUCCESS_MARKER", "Build succeeded.")

    @property
    def jenkins_configured(self) -> bool:
        return bool(self.jenkins_username and self.jenkins_api_token)


settings = Settings()
