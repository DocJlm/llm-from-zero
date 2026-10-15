"""Acquire only the adopted preference-data and scoring paths, without execution."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/multimodal-instruction/rlhfv-primary-v1'
OUT = ROOT / '.references/multimodal-instruction/rlhfv-code-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-instruction-rlhfv-code-v1.json'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    assert not MANIFEST.exists()
    tree = json.loads((BASE / 'muffin-tree.json').read_text(encoding='utf-8'))
    commit = '85d72b4b04035b6b1cf4168814739ae9e5e6e1dc'
    assert tree['sha'] == commit and not tree['truncated']
    lookup = {entry['path']: entry for entry in tree['tree']}
    selected = ['readme.md', 'utils/diff_lib.py', 'muffin/data/datasets.py', 'muffin/data/data_processors.py',
                'muffin/train/trainers.py', 'muffin/train/train_utils.py', 'muffin/train/train_muffin.py',
                'script/train/run_RLHFV.sh', 'script/train/ddpo_muffin_PATH.sh']
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    records = []
    for name in selected:
        path = OUT / name
        assert not path.exists()
        url = f'https://raw.githubusercontent.com/thunlp/muffin/{commit}/{name}'
        with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reading/1.0'}), timeout=45) as response:
            raw = response.read(1_000_001)
            status, effective = response.status, response.url
        assert len(raw) <= 1_000_000 and len(raw) == lookup[name]['size']
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert blob == lookup[name]['sha']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        records.append(dict(url=url, effective_url=effective, http_status=status, git_blob_sha1=blob,
                            identity=identity(path), reading_status='acquired_not_read'))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), repository='thunlp/muffin', commit=commit,
                  tree=identity(BASE / 'muffin-tree.json'), records=records, script=identity(Path(__file__).resolve()),
                  scope='Selected data/label/diff/scoring/config paths only. No model repository audit, weights, data parquet, GPU, API or upstream execution.')
    MANIFEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(manifest=identity(MANIFEST), files=len(records), bytes=sum(r['identity']['bytes'] for r in records))))


if __name__ == '__main__':
    main()
