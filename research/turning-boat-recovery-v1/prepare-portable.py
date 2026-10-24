"""Fresh source extraction plus the independently rebuilt, unchanged core data."""
from pathlib import Path
import hashlib, json, zipfile
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
L = R/'labs/152-turning-boat'
T = R/'tmp/turning-boat-recovery-v1'
T.mkdir(parents=True, exist_ok=True)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def put(path, value):
    with path.open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
data = R/'tmp/turning-boat-core-v1/bootstrap-extracted/152-turning-boat/data-v1'
manifest_path = L/'data-v1/manifest.json'
manifest = json.loads(manifest_path.read_bytes())
assert sha(data/'manifest.json') == sha(manifest_path) == '30a42cac5bde702925beaeab181f2b0d338cb061d151b717d60f59c5047c1745'
for row in manifest['source_files']:
    assert sha(L/row['path']) == row['sha256']
expected = {r['path'] for r in manifest['files']}|{'manifest.json'}
assert {p.relative_to(data).as_posix() for p in data.rglob('*') if p.is_file()} == expected
for row in manifest['files']:
    path = data/row['path']
    assert path.stat().st_size == row['bytes'] and sha(path) == row['sha256'], row['path']
source_files = sorted([*L.glob('*.py'), *L.glob('*.json')])
rows = [{'path': p.name, 'bytes': p.stat().st_size, 'sha256': sha(p)} for p in source_files]
archive = T/'runtime-source-v1.zip'
destination = T/'portable-source'
destination.mkdir(exist_ok=False)
with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as package:
    for path in source_files:
        package.write(path, '152-turning-boat/'+path.name)
with zipfile.ZipFile(archive) as package:
    for row in rows:
        name = '152-turning-boat/'+row['path']
        raw = package.read(name)
        assert hashlib.sha256(raw).hexdigest() == row['sha256']
        path = destination/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        assert sha(path) == row['sha256']
put(D/'portable-source-index.json', rows)
report = {'passed': True, 'source_files': len(rows), 'archive_sha256': sha(archive),
          'source_root': (destination/'152-turning-boat').relative_to(R).as_posix(),
          'data_root': data.relative_to(R).as_posix(), 'data_files_rehashed': len(expected),
          'data_manifest_sha256': sha(manifest_path), 'generator_sources_unchanged': True,
          'data_rebuild_evidence': 'research/turning-boat-core-v1/rebuilt-comparison.json',
          'data_rebuilt_again_this_turn': False,
          'scope': 'Reuse the previously independently regenerated complete core data, rehash it now, and run freshly extracted runtime sources with explicit --data. Final bundle will include all data members; this is not a claim of a new data rebuild.'}
put(D/'portable-bootstrap.json', report)
print(report)
