"""Acquire selected early LLaVA source files without importing or running them."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.util
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-llava/code-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-llava-code-v1.json'
FILES = ['README.md', 'LICENSE', 'pyproject.toml', 'llava/conversation.py',
         'llava/train/train.py', 'llava/constants.py', 'scripts/extract_mm_projector.py',
         'llava/eval/eval_gpt_review_visual.py', 'llava/eval/summarize_gpt_review.py']


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    intake = json.loads((ROOT / 'research/manifests/multimodal-llava-code-intake-v1.json').read_text(encoding='utf-8'))
    commit = intake['commit']
    tree = json.loads((ROOT / '.references/multimodal-llava/code-intake-v1/tree.json').read_text(encoding='utf-8'))
    blobs = {item['path']: item for item in tree['tree'] if item['type'] == 'blob'}
    records = []
    for name in FILES:
        item = blobs[name]
        raw, record = helper.fetch(f'https://raw.githubusercontent.com/haotian-liu/LLaVA/{commit}/{name}', OUT / name)
        blob_sha = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        assert len(raw) == item['size'] and blob_sha == item['sha']
        record.update(upstream_path=name, git_blob_sha1=blob_sha, git_blob_verified=True,
                      line_count=len(raw.decode('utf-8').splitlines()))
        records.append(record)
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='selected_sources_acquired_not_read',
                  commit=commit, version_boundary=intake['selection'], files=records,
                  upstream_code_executed=False, models_executed=False, weights_downloaded=False)
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), commit=commit,
                         files=[dict(path=r['upstream_path'], lines=r['line_count'], bytes=r['identity']['bytes']) for r in records]), ensure_ascii=False))


if __name__ == '__main__':
    main()
