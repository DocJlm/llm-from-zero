from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
manifest=json.loads((root/'PACKAGE_MANIFEST.json').read_text(encoding='utf8'))
for row in manifest['files']:
    p=(root/row['path']).resolve()
    if not p.is_relative_to(root)or not p.is_file():raise ValueError('unsafe or missing member')
    if hashlib.sha256(p.read_bytes()).hexdigest()!=row['sha256']or p.stat().st_size!=row['bytes']:raise ValueError('member changed: '+row['path'])
print(json.dumps({'passed':True,'verified_files':len(manifest['files']),'authenticity_signature':False}))
