"""Freeze selected public inference sources; never requests gated model assets."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import requests

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-unified/chameleon-code'
OUT = ROOT / 'research/manifests/multimodal-unified-chameleon-code-v1.json'
COMMIT = 'dbbe47fdbc7a3cc4982ae931fea75e227262e70a'
FILES = ['README.md', 'LICENSE', 'USE_POLICY.md', 'pyproject.toml'] + [
    'chameleon/inference/' + name + '.py' for name in
    ['vocab', 'image_tokenizer', 'chameleon', 'generation',
     'logits_processor', 'transformer', 'model_adapter', 'alignment']
]
assert not OUT.exists()
tree_path = DEST / 'tree.json'
tree = json.loads(tree_path.read_text(encoding='utf8'))
assert tree['sha'] == COMMIT and not tree.get('truncated')
entries = {row['path']: row for row in tree['tree']}
def identity(path):
    data = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest()}
record = dict(repository='facebookresearch/chameleon', commit=COMMIT,
              started_at=datetime.now(timezone.utc).isoformat(),
              state='acquiring', reading_state='not_read',
              tree=identity(tree_path), files=[], model_assets_downloaded=False)
try:
    for name in FILES:
        path = DEST / name
        assert not path.exists(), path
        url = f'https://raw.githubusercontent.com/facebookresearch/chameleon/{COMMIT}/{name}'
        response = requests.get(url, timeout=45)
        response.raise_for_status()
        data = response.content
        git_sha = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        assert git_sha == entries[name]['sha']
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        record['files'].append(dict(**identity(path), repository_path=name,
                                    git_blob_sha=git_sha, url=url,
                                    lines=len(data.decode('utf8').splitlines()), reading_state='not_read'))
    record.update(state='acquired', finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
    record.update(state='failed', error=repr(error))
    raise
finally:
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'state': record['state'], 'files': len(record['files'])}))
