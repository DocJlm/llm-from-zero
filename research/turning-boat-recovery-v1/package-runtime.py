"""Complete source/data/PNG/evidence bundle, without local tensor containers."""
from pathlib import Path, PurePosixPath
import hashlib, json, zipfile
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
L = R/'labs/152-turning-boat'
T = R/'tmp/turning-boat-recovery-v1'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def put(path, obj):
    with path.open('x', encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')
for label in ['portable-workflow', 'portable-compare', 'preservation', 'read-audit']:
    assert json.loads((D/(label+'-v1.status.json')).read_bytes())['exit_code'] == 0
bootstrap = json.loads((D/'portable-source-index.json').read_bytes())
for row in bootstrap:
    assert sha(L/row['path']) == row['sha256']
files, tensors = [], []
for path in sorted(L.rglob('*')):
    if not path.is_file():
        continue
    name = path.relative_to(R).as_posix()
    row = {'path': name, 'bytes': path.stat().st_size, 'sha256': sha(path)}
    if '.pt' in path.name:
        assert path.suffix == '.pt', 'Unexpected partial tensor container: '+name
        tensors.append(row)
    else:
        assert path.suffix in ['.py', '.json', '.jsonl', '.md', '.png', '.gif', '.log'], name
        files.append(row)
archive = T/'turning-boat-runtime-v1.zip'
with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=6) as package:
    for row in files:
        path = R/row['path']
        name = path.relative_to(L.parent).as_posix()
        info = zipfile.ZipInfo(name, date_time=(2026, 10, 25, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o100644 << 16
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == row['sha256']
        package.writestr(info, raw)
with zipfile.ZipFile(archive) as package:
    assert len(package.namelist()) == len(set(package.namelist())) == len(files)
    for row in files:
        name = Path(row['path']).relative_to('labs').as_posix()
        pure = PurePosixPath(name)
        assert not pure.is_absolute() and '..' not in pure.parts
        raw = package.read(name)
        assert len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']
put(D/'lab-file-index.json', files)
put(D/'local-tensor-index.json', {'files': tensors, 'count': len(tensors), 'bytes': sum(r['bytes'] for r in tensors),
                               'local_only': True, 'includes_deliberately_invalid_test_fixtures': True})
report = {'passed': True, 'members': len(files), 'payload_bytes': sum(r['bytes'] for r in files),
          'archive': archive.relative_to(R).as_posix(), 'archive_bytes': archive.stat().st_size, 'archive_sha256': sha(archive),
          'all_ZIP_members_read_and_hashed': True, 'source_data_and_recorded_PNGs_included': True,
          'tensor_containers_excluded': len(tensors), 'dependencies_or_upstream_snapshots_included': False,
          'portable_execution': 'portable-comparison.json', 'portable_bootstrap': 'portable-bootstrap.json',
          'portable_source_members_match_this_bundle': True,
          'data_policy': 'All original data members bundled. The unchanged data were independently rebuilt in the core stage and all 16394 files rehashed before this runtime workflow.',
          'extraction_scope_this_turn': 'Fresh runtime source extraction and complete runtime reconstruction; complete data extraction/rebuild evidence is retained from the unchanged core stage.',
          'whole_book_or_full_learning_acceptance': False}
put(D/'package-v1.json', report)
print({k: report[k] for k in ['passed', 'members', 'payload_bytes', 'archive_bytes', 'tensor_containers_excluded']})
