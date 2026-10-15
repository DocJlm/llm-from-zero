"""Acquire only source paths adopted for the 1606 extraction/deduplication explanation."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-instruction/obelics-code-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-instruction-obelics-code-v1.json'
COMMIT = 'c50923f346abda02aa35fb48872266ac5dc8d896'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not MANIFEST.exists()
    tree = json.loads((OUT / 'tree.json').read_text(encoding='utf-8'))
    assert not tree['truncated'] and tree['sha'] == COMMIT
    lookup = {item['path']: item for item in tree['tree']}
    selected = ['LICENSE', 'requirements.txt', 'obelics/processors/pre_extraction_simplificator.py',
                'obelics/processors/web_document_extractor.py', 'obelics/processors/web_document_line_deduplication.py',
                'build_obelics/11_02_get_docs_to_remove_by_set_img_urls_dedup.py']
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    records = []
    for name in selected:
        path = OUT / name
        assert not path.exists()
        url = f'https://raw.githubusercontent.com/huggingface/OBELICS/{COMMIT}/{name}'
        with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reading/1.0'}), timeout=45) as response:
            raw = response.read(1_000_001)
            assert len(raw) <= 1_000_000
            status, effective = response.status, response.url
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        assert blob == lookup[name]['sha'] and len(raw) == lookup[name]['size']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        records.append(dict(url=url, effective_url=effective, http_status=status, git_blob_sha1=blob,
                            identity=identity(path), reading_status='acquired_not_read'))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), repository='huggingface/OBELICS', commit=COMMIT,
                  status='selected_sources_acquired_not_read', tree=identity(OUT / 'tree.json'),
                  records=records, script=identity(Path(__file__).resolve()),
                  scope='Selected structure and deduplication source only; no full-repository claim, upstream execution or dataset crawling.')
    MANIFEST.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(manifest=identity(MANIFEST), files=len(records), bytes=sum(item['identity']['bytes'] for item in records))))


if __name__ == '__main__':
    main()
