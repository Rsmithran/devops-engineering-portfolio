from __future__ import annotations

import json, requests

SYSTEM="""You are a strict BuildBot request extractor. Return JSON only. Extract explicit GitHub URLs, explicit branch names, requested artifact filenames, and action. Never invent a URL, branch, job, or repository mapping. If a branch is not explicitly stated, return null. Schema: {\"action\":\"build|abort\",\"items\":[{\"repo\":string,\"branch\":string|null,\"artifacts\":[string]}]}."""

class OllamaError(Exception): pass

class OllamaExtractor:
    def __init__(self, base_url, model, timeout=45, verify=True, ca_bundle=""):
        self.url=base_url.rstrip('/') + '/chat/completions'
        self.model=model
        self.timeout=timeout
        self.verify=ca_bundle if ca_bundle else verify
    def extract(self, text: str):
        if not self.url or not self.model: raise OllamaError("Ollama is not configured")
        payload={"model":self.model,"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":text}],"temperature":0,"max_tokens":500}
        r=requests.post(self.url,json=payload,timeout=self.timeout,verify=self.verify)
        r.raise_for_status()
        data=r.json()
        content=data["choices"][0]["message"]["content"]
        content=content.strip()
        if content.startswith('```'):
            content=content.strip('`')
            if content.lower().startswith('json'): content=content[4:].strip()
        return json.loads(content)
