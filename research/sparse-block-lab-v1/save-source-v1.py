from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks';out=D/'source-v1';assert not out.exists();out.mkdir()
rows=[]
for name in ['worlds.py','reference.py','check-data.py','run-reference.py']:
    b=(L/name).read_bytes();(out/name).write_bytes(b);rows.append({'file':name,'sha256':hashlib.sha256(b).hexdigest()})
(out/'manifest.json').write_text(json.dumps({'reason':'Preserve actual v1 source before stricter digest andCSR bool-identity validation','files':rows},indent=2)+'\n',encoding='utf8')
