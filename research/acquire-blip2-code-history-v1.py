"""Preserve the targeted public revision evidence found during source reading."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.util
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-blip2/code-history-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-blip2-code-history-v1.json'
FREEZE = '0e9a3ecfa5dc668761ce6c0e3cf827578e8593c4'
LENGTH = '6491de0fe8e01bf438aab9f175466eff16dc3bf8'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    records = []
    query = 'https://api.github.com/repos/salesforce/LAVIS/commits?path=lavis/models/blip2_models/blip2_qformer.py&since=2023-01-31T00%3A00%3A00Z&until=2023-03-01T00%3A00%3A00Z&per_page=100'
    raw, record = helper.fetch(query, OUT / 'qformer-commits.json')
    records.append(record)
    history = json.loads(raw)
    assert {FREEZE, LENGTH}.issubset({item['sha'] for item in history})
    selected = []
    for commit, filename in [(FREEZE, 'freeze-fix-commit.json'), (LENGTH, 'text-length-fix-commit.json')]:
        raw, record = helper.fetch('https://api.github.com/repos/salesforce/LAVIS/commits/' + commit, OUT / filename)
        records.append(record)
        metadata = json.loads(raw)
        assert metadata['sha'] == commit
        paths = ['lavis/models/blip2_models/blip2_qformer.py']
        if commit == FREEZE:
            paths += ['lavis/models/blip2_models/blip2_opt.py', 'lavis/models/blip2_models/blip2_t5.py']
        for path in paths:
            item = next(f for f in metadata['files'] if f['filename'] == path)
            patch = item['patch'].encode('utf-8')
            selected.append(dict(commit=commit, parents=[p['sha'] for p in metadata['parents']],
                                 upstream_path=path, patch_utf8_bytes=len(patch),
                                 patch_sha256=hashlib.sha256(patch).hexdigest(),
                                 patch_scope='GitHub API file patch relative to immediate parent; not full source file',
                                 source=record['identity']))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                  status='targeted_revision_acquisition_only_see_reading_ledger', records=records,
                  listed_commits=[dict(sha=c['sha'], date=c['commit']['committer']['date']) for c in history],
                  selected_file_patches=selected, upstream_code_executed=False)
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), selected_patches=len(selected)), ensure_ascii=False))


if __name__ == '__main__':
    main()
