"""Read only public statements and split metadata; no certificate/label access."""
from pathlib import Path
from common import read,read_lines,file_sha,digest
def load_public(path):
 root=Path(path);m=read(root/'MANIFEST.json')
 for name in ['problems.jsonl','metadata.jsonl']:
  if file_sha(root/name)!=m['files'][name]:raise ValueError('Public input SHA mismatch')
 problems=read_lines(root/'problems.jsonl');meta=read_lines(root/'metadata.jsonl');ids=[p['id'] for p in problems]
 if len(ids)!=len(set(ids)) or len(meta)!=len(ids) or [x['problem_id'] for x in meta]!=ids:raise ValueError('Public ID contract mismatch')
 return problems,meta,digest(m)
