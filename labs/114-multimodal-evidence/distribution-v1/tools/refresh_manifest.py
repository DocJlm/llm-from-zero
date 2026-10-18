"""Refresh identity after an intentional source or frontend change, before building."""
from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parents[1]/'src/llm_evidence_assistant'
files=[{'path':p.relative_to(root).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='package-manifest.json']
(root/'package-manifest.json').write_bytes(json.dumps({'schema':'lab114.package.v1','version':'0.1.0.dev1','files':files},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
print(json.dumps({'package_members':len(files)}))
