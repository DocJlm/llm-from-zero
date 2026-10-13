"""Acquire the exact Transformers fork revision pinned by the early LLaVA package."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.util
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-llava/transformers-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-llava-transformers-v1.json'
FILES = ['src/transformers/models/llama/modeling_llama.py',
         'src/transformers/models/llama/configuration_llama.py', 'LICENSE']


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT / 'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    dependency = ROOT / '.references/multimodal-llava/code-v1/pyproject.toml'
    commit = re.search(r'transformers_llava\.git@([a-f0-9]{40})', dependency.read_text(encoding='utf-8')).group(1)
    raw, tree_record = helper.fetch(
        f'https://api.github.com/repos/haotian-liu/transformers_llava/git/trees/{commit}?recursive=1', OUT / 'tree.json')
    tree = json.loads(raw)
    assert not tree['truncated']
    blobs = {item['path']: item for item in tree['tree'] if item['type'] == 'blob'}
    records = []
    for name in FILES:
        item = blobs[name]
        raw, record = helper.fetch(f'https://raw.githubusercontent.com/haotian-liu/transformers_llava/{commit}/{name}', OUT / name)
        blob_sha = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        assert len(raw) == item['size'] and blob_sha == item['sha']
        record.update(upstream_path=name, git_blob_sha1=blob_sha, git_blob_verified=True,
                      line_count=len(raw.decode('utf-8').splitlines()))
        records.append(record)
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='selected_sources_acquired_not_read',
                  commit=commit, selection='Exact commit in early LLaVA pyproject.toml and README, not a modern Transformers install',
                  dependency=helper.identity(dependency), tree_record=tree_record, files=records,
                  upstream_code_executed=False, dependency_installed=False, weights_downloaded=False)
    helper.save(MANIFEST, (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST), commit=commit,
                         files=[dict(path=r['upstream_path'], lines=r['line_count'], bytes=r['identity']['bytes']) for r in records]), ensure_ascii=False))


if __name__ == '__main__':
    main()
