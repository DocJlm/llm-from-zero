"""Acquire an allowlist of small source/config files; never load remote code or weights."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'OpenGVLab/InternVL-Chat-V1-5'
REVISION = '5fde09e092da1be5a86ffdae196913570f81c5ad'
FILES = ('README.md', 'config.json', 'preprocessor_config.json',
         'configuration_internvl_chat.py', 'configuration_intern_vit.py',
         'configuration_internlm2.py', 'modeling_internvl_chat.py', 'conversation.py')
OUT = ROOT / '.references/multimodal-resolution/internvl15-code-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-resolution-internvl15-code-v1.json'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())


def acquire(url, path):
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-research/1.0'}), timeout=45) as r:
        data = r.read(2 * 1024 * 1024 + 1)
        assert len(data) <= 2 * 1024 * 1024, 'small-file acquisition limit exceeded'
        with path.open('xb') as f:
            f.write(data)
        return dict(url=url, effective_url=r.geturl(), http_status=r.status,
                    acquired_utc=datetime.now(timezone.utc).isoformat(), identity=identity(path),
                    reading_status='acquired_not_read')


def main():
    assert not OUT.exists() and not MANIFEST.exists()
    OUT.mkdir(parents=True)
    records = [acquire(f'https://huggingface.co/api/models/{MODEL}/revision/{REVISION}', OUT / 'repository.json')]
    meta = json.loads((OUT / 'repository.json').read_text(encoding='utf-8'))
    assert meta['sha'] == REVISION
    names = {x['rfilename'] for x in meta['siblings']}
    assert set(FILES) <= names
    for name in FILES:
        records.append(acquire(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}', OUT / name))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), model=MODEL, revision=REVISION,
                  status='acquired_not_read', records=records, script=identity(Path(__file__)),
                  weights_downloaded=False, upstream_code_executed=False,
                  note='This pinned model repository is a 2025 snapshot; do not label it the 2024 release commit.')
    with MANIFEST.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(dict(files=len(FILES), revision=REVISION, manifest=identity(MANIFEST))))


if __name__ == '__main__':
    main()
