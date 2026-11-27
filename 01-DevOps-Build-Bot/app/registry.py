from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path
from urllib.parse import urlparse, quote
import requests
from .models import BuildDefinition

class RegistryError(Exception): pass

class BuildRegistry:
    def __init__(self, path: Path):
        raw=json.loads(path.read_text(encoding="utf-8"))
        self.definitions=[]
        for x in raw.get("build_definitions", []):
            self.definitions.append(BuildDefinition(
                id=x["id"], name=x["name"], repository=self.normalize_repo(x["repository"]),
                jenkins_job=x["jenkins_job"], branches=tuple(x.get("branches", x.get("branch_patterns", ["main"]))),
                description=x.get("description", "")
            ))

    @staticmethod
    def normalize_repo(url: str) -> str:
        u=url.strip()
        if not u.startswith("https://github.com/"):
            return u
        u=u.rstrip("/")
        return u[:-4] if u.lower().endswith(".git") else u

    def resolve(self, repo: str, branch: str) -> BuildDefinition:
        nr=self.normalize_repo(repo)
        for d in self.definitions:
            if d.repository.lower()==nr.lower():
                # Branch names are canonicalized to the configured spelling for
                # demo ergonomics (e.g. `Trunk` -> `trunk`) while still requiring
                # an explicit branch. Jenkins/GitHub then receive the real branch.
                if not any(fnmatch.fnmatchcase(branch, p) or fnmatch.fnmatchcase(branch.lower(), p.lower()) for p in d.branches):
                    raise RegistryError(f"Branch '{branch}' is not configured for {d.name}. Allowed: {', '.join(d.branches)}")
                return d
        raise RegistryError(f"Repository is not configured in BuildBot: {repo}")

    def canonical_branch(self, repo: str, branch: str) -> str:
        nr=self.normalize_repo(repo)
        for d in self.definitions:
            if d.repository.lower()==nr.lower():
                for pattern in d.branches:
                    if branch.lower() == pattern.lower():
                        return pattern
        return branch

    def all(self): return list(self.definitions)

    @staticmethod
    def remote_branch_exists(repo: str, branch: str, timeout: int = 8) -> tuple[bool, str]:
        """Verify a public GitHub branch without inventing credentials.
        Returns (known, message): known=False means GitHub could not be reached.
        """
        u=BuildRegistry.normalize_repo(repo)
        parts=u.rstrip('/').split('/')
        if len(parts) < 5:
            return False, "Invalid GitHub repository URL."
        owner, name = parts[-2], parts[-1]
        api=f"https://api.github.com/repos/{owner}/{name}/branches/{quote(branch, safe='')}"
        try:
            r=requests.get(api, headers={"Accept":"application/vnd.github+json"}, timeout=timeout)
            if r.status_code == 200:
                return True, f"GitHub branch '{branch}' exists."
            if r.status_code == 404:
                return True, f"GitHub branch '{branch}' does not exist."
            return False, f"GitHub branch verification returned HTTP {r.status_code}."
        except requests.RequestException as exc:
            return False, f"GitHub branch verification unavailable: {type(exc).__name__}."
