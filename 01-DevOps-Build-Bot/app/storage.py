from __future__ import annotations
import json, sqlite3, threading, time
from dataclasses import asdict
from pathlib import Path
from .models import BuildRequest

class Store:
    def __init__(self,path:Path):
        self.path=path; self.lock=threading.Lock(); self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path) as c:
            c.execute('CREATE TABLE IF NOT EXISTS builds (request_id TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS app_state (state_key TEXT PRIMARY KEY, data TEXT NOT NULL, updated REAL NOT NULL)')
    def save(self,r:BuildRequest):
        with self.lock, sqlite3.connect(self.path) as c:
            c.execute('INSERT OR REPLACE INTO builds VALUES (?,?,?)',(r.request_id,json.dumps(asdict(r)),time.time()))
    def get(self,rid):
        with sqlite3.connect(self.path) as c:
            row=c.execute('SELECT data FROM builds WHERE request_id=?',(rid,)).fetchone()
        if not row:return None
        return BuildRequest(**json.loads(row[0]))

    def set_app_state(self, key, value):
        """Persist small UI state (conversation and workspace mode) across refreshes."""
        with self.lock, sqlite3.connect(self.path) as c:
            c.execute(
                'INSERT OR REPLACE INTO app_state (state_key, data, updated) VALUES (?,?,?)',
                (str(key), json.dumps(value), time.time()),
            )

    def get_app_state(self, key, default=None):
        with sqlite3.connect(self.path) as c:
            row = c.execute('SELECT data FROM app_state WHERE state_key=?', (str(key),)).fetchone()
        if not row:
            return default
        try:
            return json.loads(row[0])
        except (TypeError, json.JSONDecodeError):
            return default
    def recent(self,limit=50):
        with sqlite3.connect(self.path) as c:
            rows=c.execute('SELECT data FROM builds ORDER BY updated DESC LIMIT ?',(limit,)).fetchall()
        return [BuildRequest(**json.loads(x[0])) for x in rows]
    def terminal(self, limit=50):
        return [x for x in self.recent(max(limit * 2, 100)) if x.status in {"SUCCESS", "FAILURE", "ABORTED", "CANCELLED", "ERROR"}][:limit]

    def active(self):
        # Local active state is intentionally retained until Jenkins reconciliation
        # proves a terminal result. This avoids false negatives during transient API failures.
        return sorted((x for x in self.recent(300) if x.status in {'QUEUED','RUNNING','VALIDATING'}), key=lambda x: (x.created_at, x.request_id), reverse=True)

    def active_count(self):
        return len(self.active())

    def estimated_duration(self, job, samples=5):
        """Return the median recent terminal duration for a job, if available."""
        durations = []
        for item in self.recent(300):
            if item.job != job or item.status not in {"SUCCESS", "FAILURE", "ABORTED"}:
                continue
            if item.started_at and item.finished_at and item.finished_at >= item.started_at:
                durations.append(item.finished_at - item.started_at)
            if len(durations) >= samples:
                break
        if not durations:
            return None
        durations.sort()
        mid = len(durations) // 2
        return durations[mid] if len(durations) % 2 else (durations[mid - 1] + durations[mid]) / 2

    def live_recent(self, retention_seconds=120, limit=40):
        """Return active builds plus recently completed builds for the live panel."""
        now = time.time()
        rows = self.recent(max(limit * 3, 100))
        out = []
        terminal = {'SUCCESS', 'FAILURE', 'ABORTED', 'CANCELLED', 'ERROR'}
        for x in rows:
            if x.status in {'QUEUED', 'RUNNING', 'VALIDATING'}:
                out.append(x)
            elif x.status in terminal and x.finished_at and (now - x.finished_at) <= retention_seconds:
                out.append(x)
            if len(out) >= limit:
                break
        return out
