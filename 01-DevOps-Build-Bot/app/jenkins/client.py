from __future__ import annotations

import re, time
from urllib.parse import quote
import requests

class JenkinsError(Exception): pass

class JenkinsClient:
    def __init__(self, base_url, username, token, timeout=20):
        self.base=base_url.rstrip('/')
        self.timeout=timeout
        self.session=requests.Session()
        self.session.auth=(username, token) if username and token else None
        self._crumb=None

    def _headers(self):
        h={"Accept":"application/json","Cache-Control":"no-cache"}
        if self._crumb: h[self._crumb[0]]=self._crumb[1]
        return h

    def _get_crumb(self):
        r=self.session.get(self.base+'/crumbIssuer/api/json',timeout=self.timeout)
        if r.ok:
            d=r.json(); self._crumb=(d.get('crumbRequestField'),d.get('crumb')) if d.get('crumbRequestField') else None

    def _request(self, method, path, **kwargs):
        url=self.base+path
        headers=dict(kwargs.pop('headers',{}) or {})
        merged=self._headers(); merged.update(headers)
        r=self.session.request(method,url,headers=merged,timeout=self.timeout,**kwargs)
        if r.status_code==403 and not self._crumb:
            try:
                self._get_crumb()
                merged=self._headers(); merged.update(headers)
                r=self.session.request(method,url,headers=merged,timeout=self.timeout,**kwargs)
            except Exception: pass
        return r

    def health(self):
        r=self._request('GET','/api/json?tree=mode,version,jobs[name,url,color]')
        r.raise_for_status(); return r.json()

    @staticmethod
    def job_path(job):
        return '/job/' + '/job/'.join(quote(x,safe='') for x in job.split('/'))

    def trigger(self, job, params):
        q=self.job_path(job)+'/buildWithParameters'
        r=self._request('POST',q,data=params,allow_redirects=False)
        if r.status_code not in (200,201,202,302):
            raise JenkinsError(f"Jenkins trigger failed: HTTP {r.status_code}: {r.text[:500]}")
        loc=r.headers.get('Location')
        if not loc: raise JenkinsError('Jenkins accepted the request but did not return a queue Location header.')
        if loc.startswith(self.base): return loc
        return self.base+loc if loc.startswith('/') else loc

    def queue(self, queue_url):
        path=queue_url[len(self.base):] if queue_url.startswith(self.base) else queue_url
        r=self._request('GET',path+'api/json?tree=cancelled,why,blocked,stuck,executable[number,url]')
        r.raise_for_status(); return r.json()

    def wait_for_build(self, queue_url, timeout=180):
        end=time.time()+timeout
        while time.time()<end:
            q=self.queue(queue_url)
            if q.get('cancelled'): raise JenkinsError('Jenkins queue item was cancelled.')
            ex=q.get('executable')
            if ex: return int(ex['number']), ex.get('url')
            time.sleep(1)
        raise JenkinsError('Timed out waiting for Jenkins queue item.')

    def build(self, job, number):
        tree = (
            'number,building,result,url,timestamp,duration,displayName,'
            'artifacts[fileName,relativePath],'
            'actions[causes[userId,userName,shortDescription],parameters[name,value]]'
        )
        r=self._request('GET', self.job_path(job)+f'/{number}/api/json?tree={tree}')
        r.raise_for_status(); return r.json()

    def find_matching_build(self, job, params, created_after=0.0, limit=30):
        """Find a Jenkins build created for the supplied BuildBot parameters.

        Queue items can disappear from Jenkins after execution, especially after
        a restart or queue cleanup. In that case BuildBot must not remain stuck
        forever in QUEUED; we correlate the recent Jenkins build parameters with
        the request that triggered them.
        """
        tree = (
            'builds[number,building,result,url,timestamp,duration,'
            'actions[parameters[name,value]]]')
        r = self._request('GET', self.job_path(job)+f'/api/json?tree={tree}&limit={int(limit)}')
        r.raise_for_status()
        candidates = []
        wanted = {str(k): str(v) for k, v in (params or {}).items()}
        threshold_ms = max(0, (float(created_after) - 30.0) * 1000.0)
        for b in r.json().get('builds', []) or []:
            ts = float(b.get('timestamp') or 0)
            if ts and ts < threshold_ms:
                continue
            actual = {}
            for action in b.get('actions', []) or []:
                for item in action.get('parameters', []) or []:
                    if item.get('name') is not None:
                        actual[str(item.get('name'))] = str(item.get('value', ''))
            keys = [k for k in ('GITHUB_URL','BRANCH','SCENARIO') if k in wanted]
            # A build is a match only when Jenkins exposes every requested
            # correlation parameter and every value matches exactly. Never
            # treat a missing parameter as a match; doing so can attach two
            # concurrent BuildBot requests to the wrong Jenkins build.
            if keys and all(k in actual and actual[k] == wanted[k] for k in keys):
                candidates.append(b)
        # Correlate by the build closest to the request creation time. Using the
        # newest matching build is unsafe when several BuildBot requests use the
        # same repo/branch/scenario concurrently: they could all attach to one
        # completed Jenkins build and leave the other local requests stale.
        candidates.sort(key=lambda x: abs((float(x.get('timestamp') or 0) / 1000.0) - float(created_after)))
        return candidates[0] if candidates else None

    def console(self, job, number):
        r=self._request('GET',self.job_path(job)+f'/{number}/consoleText')
        r.raise_for_status(); return r.text

    def tail(self, job, number, lines=25):
        text=self.console(job,number)
        return text.splitlines()[-lines:]

    def abort(self, job, number):
        r=self._request('POST',self.job_path(job)+f'/{number}/stop',allow_redirects=False)
        if r.status_code not in (200,201,202,302):
            raise JenkinsError(f'Unable to abort build #{number}: HTTP {r.status_code}: {r.text[:500]}')

    def cancel_queue(self, queue_url):
        path=queue_url[len(self.base):] if queue_url.startswith(self.base) else queue_url
        r=self._request('POST',path.rstrip('/')+'/cancel',allow_redirects=False)
        if r.status_code not in (200,201,202,302):
            raise JenkinsError(f'Unable to cancel queued build: HTTP {r.status_code}: {r.text[:500]}')

    def artifact_entries(self, job, number):
        """Return archived artifact metadata plus direct Jenkins URLs."""
        # Reuse the same build endpoint used by lifecycle reconciliation. This
        # avoids depending on Jenkins' response to a second specialised tree query.
        data = self.build(job, number)
        entries = []
        for a in data.get('artifacts', []) or []:
            rel = a.get('relativePath') or a.get('fileName') or ''
            if rel:
                entries.append({
                    'fileName': a.get('fileName') or rel.split('/')[-1],
                    'relativePath': rel,
                    'url': self.base + self.job_path(job) + f'/{number}/artifact/{quote(rel, safe="/")}',
                })
        return entries

    def download_artifacts(self, job, number, entries):
        out = []
        for e in entries:
            rel = e['relativePath']
            file_response = self._request('GET', self.job_path(job) + f'/{number}/artifact/{quote(rel, safe="/")}')
            file_response.raise_for_status()
            out.append((rel, file_response.content))
        return out

    def artifacts(self, job, number):
        entries = self.artifact_entries(job, number)
        return self.download_artifacts(job, number, entries)

    def artifact_directory_url(self, job, number):
        return self.base + self.job_path(job) + f'/{number}/artifact/'


    def recent_builds(self, job, limit=20):
        return self.history(job, limit)

    def history(self, job, limit=10):
        n = int(limit)
        r=self._request('GET',self.job_path(job)+f'/api/json?tree=builds[number,result,building,url,timestamp,duration]{{0,{n}}}')
        r.raise_for_status(); return r.json().get('builds',[])[:n]
