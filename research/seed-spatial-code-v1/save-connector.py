"""Persist exact public connector source bytes and verify the pinned Git blob identity."""
from pathlib import Path
import datetime, hashlib, json, sys
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
tree = json.loads((R / '.references/seed-spatial-primary-v1/da3-repository/tree.json').read_bytes())
blobs = {x['path']: x['sha'] for x in tree['tree'] if x['type'] == 'blob'}
items = json.loads(Path(sys.argv[1]).read_bytes()) if len(sys.argv) > 1 else json.load(sys.stdin)
saved = []
for x in items:
    rel = x['path']
    b = x['content'].encode('utf8')
    sha = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
    assert sha == x['sha'] == blobs[rel], (rel, sha, x['sha'], blobs[rel])
    p = R / '.references' / D.name / 'da3' / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('xb') as f:
        f.write(b)
    row = {'path': p.relative_to(R).as_posix(), 'repository_path': rel, 'bytes': len(b),
           'lines': len(b.decode().splitlines()), 'sha256': hashlib.sha256(b).hexdigest(), 'git_blob': sha,
           'url': x['url'], 'commit': '3d835ec1a5802d64a8b8b15f817a1ab54809bfe4',
           'retrieved_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
           'method': 'GitHub connector fetch_file; full UTF-8 content; verified against previously pinned tree',
           'reading_state_at_acquisition': 'unread', 'executed': False}
    with (D / 'acquired.jsonl').open('a', encoding='utf8', newline='\n') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
    saved.append({'path': rel, 'lines': row['lines'], 'bytes': len(b), 'blob_verified': True})
print(json.dumps(saved))
