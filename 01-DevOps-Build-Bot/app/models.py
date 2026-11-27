from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

STATUSES = {"VALIDATING", "QUEUED", "RUNNING", "SUCCESS", "FAILURE", "ABORTED", "CANCELLED", "ERROR"}

@dataclass(frozen=True)
class BuildDefinition:
    id: str
    name: str
    repository: str
    jenkins_job: str
    branches: tuple[str, ...]
    description: str = ""

@dataclass
class BuildRequest:
    request_id: str
    repository: str
    branch: str
    job: str
    definition_id: str
    artifacts: list[str] = field(default_factory=list)
    scenario: str = "SUCCESS"
    parameters: dict[str, str] = field(default_factory=dict)
    queue_url: str | None = None
    queue_id: int | None = None
    build_number: int | None = None
    build_url: str | None = None
    status: str = "VALIDATING"
    created_at: float = 0.0
    started_at: float | None = None
    finished_at: float | None = None
    failure_tail: list[str] = field(default_factory=list)
    live_tail: list[str] = field(default_factory=list)
    aborter: str | None = None
    abort_requested: bool = False
    triggered_by: str | None = None
    notification_status: list[str] = field(default_factory=list)
    artifact_paths: list[str] = field(default_factory=list)
    artifact_urls: list[dict[str, str]] = field(default_factory=list)
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """Return a plain dict copy of this request. Prefer dataclasses.asdict() for serialisation."""
        return self.__dict__.copy()

    def sftp_artifact_dir(self, base: str) -> str:
        name = f"{self.job}-{self.build_number or self.request_id}"
        return f"{base.rstrip('/')}/{name}"
