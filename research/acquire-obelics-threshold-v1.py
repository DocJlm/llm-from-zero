"""Pin the two numbered-pipeline files needed to resolve paragraph counting."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-instruction/obelics-code-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-instruction-obelics-threshold-v1.json'
COMMIT = 'c50923f346abda02aa35fb48872266ac5dc8d896'


def identity(path):
    raw = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main():
    assert not MANIFEST.exists(), 'Keep the earlier acquisition record.'
    tree = json.loads((OUT / 'tree.json').read_text(encoding='utf-8'))
    assert tree['sha'] == COMMIT and not tree['truncated']
    entries = {entry['path']: entry for entry in tree['tree']}
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    records = []
    for name in ['build_obelics/09_04_get_domain_to_duplicated_texts.py',
                 'build_obelics/09_05_merge_domain_to_duplicated_texts_sharded.py']:
        path = OUT / name
        assert not path.exists()
        url = f'https://raw.githubusercontent.com/huggingface/OBELICS/{COMMIT}/{name}'
        with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reading/1.0'}), timeout=45) as response:
            raw = response.read(1_000_001)
            status, effective_url = response.status, response.url
        assert len(raw) <= 1_000_000 and len(raw) == entries[name]['size']
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert blob == entries[name]['sha']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        records.append(dict(url=url, effective_url=effective_url, http_status=status,
                            git_blob_sha1=blob, identity=identity(path), reading_status='acquired_not_read'))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), repository='huggingface/OBELICS',
                  commit=COMMIT, tree=identity(OUT / 'tree.json'), records=records,
                  script=identity(Path(__file__).resolve()),
                  reason='Resolve paper versus generic helper versus numbered-pipeline paragraph threshold; no upstream execution.')
    MANIFEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(manifest=identity(MANIFEST), file_count=len(records))))


if __name__ == '__main__':
    main()
