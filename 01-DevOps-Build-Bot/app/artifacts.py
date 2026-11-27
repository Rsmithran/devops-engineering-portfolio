from __future__ import annotations
from pathlib import Path
import re

def safe_name(name): return re.sub(r'[^A-Za-z0-9._-]+','_',name)

def stage(root:Path, request_id:str, artifacts):
    dest=root/request_id; dest.mkdir(parents=True,exist_ok=True); paths=[]
    for rel,data in artifacts:
        p=dest/safe_name(Path(rel).name); p.write_bytes(data); paths.append(str(p))
    return paths
