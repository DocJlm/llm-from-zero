"""Continue the explicit metadata intake; only allowlisted small files, never weights."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video/qwen3vl-contract-v1'
OUT = ROOT / 'research/manifests/multimodal-video-qwen3vl-contract-v1.json'
MODEL = 'Qwen/Qwen3-VL-2B-Instruct'
REVISION = '89644892e4d85e24eaac8bacfd4f463576704203'
TF_COMMIT = '47b0e478f324b54f177ea7998a0791870fdd0324'
MODEL_FILES = ['README.md', 'chat_template.json', 'config.json', 'generation_config.json',
               'merges.txt', 'preprocessor_config.json', 'tokenizer.json', 'tokenizer_config.json',
               'video_preprocessor_config.json', 'vocab.json']
BASE_FILES = ['video_processing_utils.py', 'video_utils.py', 'processing_utils.py']


def identity(path):
    b = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists() or (DEST / 'model').exists() or (DEST / 'transformers').exists():
        raise SystemExit('Preserve completed or partial acquisition; inspect outcome.')
    metadata_path = DEST / 'model-metadata.json'
    meta = json.loads(metadata_path.read_text(encoding='utf-8'))
    assert meta['sha'] == REVISION and meta['id'] == MODEL
    inventory = {x['rfilename']: x for x in meta['siblings']}
    for name in MODEL_FILES:
        assert name in inventory and inventory[name]['size'] < 16 * 1024 * 1024
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    record = {'acquired_at': datetime.now(timezone.utc).isoformat(), 'complete': False,
              'model': MODEL, 'revision': REVISION, 'transformers_commit': TF_COMMIT,
              'metadata': identity(metadata_path), 'metadata_evidence': '1320db',
              'reading_state': 'not_read', 'weights_requested': False,
              'repository_has_standalone_LICENSE': 'LICENSE' in inventory,
              'license_metadata': meta.get('cardData', {}).get('license'), 'files': []}

    def fetch(url, path, size=None, blob=None):
        with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=40) as response:
            data = response.read(16 * 1024 * 1024 + 1)
            effective = response.url
        assert len(data) <= 16 * 1024 * 1024
        if size is not None:
            assert len(data) == size
        if blob is not None:
            assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == blob
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        item = {**identity(path), 'url': url, 'effective_url': effective, 'reading_state': 'not_read'}
        if blob is not None:
            item['git_blob_verified'] = blob
        record['files'].append(item)
        OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
        return item

    try:
        for name in MODEL_FILES:
            fetch(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}', DEST / 'model' / name,
                  inventory[name]['size'], inventory[name]['blobId'])
        for name in BASE_FILES:
            item = fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{TF_COMMIT}/src/transformers/{name}',
                         DEST / 'transformers' / name)
            installed = Path(importlib.metadata.distribution('transformers').locate_file('transformers/' + name))
            item['matches_installed_file'] = installed.read_bytes() == (ROOT / item['path']).read_bytes()
            item['lines'] = len((ROOT / item['path']).read_text(encoding='utf-8').splitlines())
        record['complete'] = True
    except Exception as exc:
        record['error'] = repr(exc)
        raise
    finally:
        OUT.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))
    print(json.dumps({'model': MODEL, 'revision': REVISION, 'files': len(record['files']),
                      'bytes': sum(x['bytes'] for x in record['files']), 'weights': False, 'read': False}))


if __name__ == '__main__':
    main()
