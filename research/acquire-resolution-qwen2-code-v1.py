"""Pin small Qwen2-VL model inputs and an installed Transformers implementation; no weights."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'Qwen/Qwen2-VL-2B-Instruct'
REVISION = '895c3a49bc3fa70a340399125c650a463535e71c'
TRANSFORMERS = '47b0e478f324b54f177ea7998a0791870fdd0324'
MODEL_FILES = ('LICENSE', 'README.md', 'chat_template.json', 'config.json', 'generation_config.json',
               'merges.txt', 'model.safetensors.index.json', 'preprocessor_config.json',
               'tokenizer.json', 'tokenizer_config.json', 'vocab.json')
CODE_FILES = ['src/transformers/models/qwen2_vl/' + name for name in (
    'configuration_qwen2_vl.py', 'image_processing_qwen2_vl.py', 'image_processing_qwen2_vl_fast.py',
    'modeling_qwen2_vl.py', 'processing_qwen2_vl.py', 'video_processing_qwen2_vl.py')]
CODE_FILES += ['src/transformers/models/qwen2/tokenization_qwen2_fast.py',
               'docs/source/en/model_doc/qwen2_vl.md', 'LICENSE']
OUT = ROOT / '.references/multimodal-resolution/qwen2-vl-code-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-resolution-qwen2-vl-code-v1.json'


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest())


def fetch(url, path):
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-research/1.0'}), timeout=45) as response:
        data = response.read(16 * 1024 * 1024 + 1)
        assert len(data) <= 16 * 1024 * 1024, 'Explicit small-file limit exceeded'
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(data)
        return dict(url=url, effective_url=response.geturl(), http_status=response.status,
                    acquired_utc=datetime.now(timezone.utc).isoformat(), identity=identity(path),
                    reading_status='acquired_not_read')


def main():
    assert not OUT.exists() and not MANIFEST.exists(), 'Use a new revision rather than overwrite evidence.'
    OUT.mkdir(parents=True)
    metadata = fetch(f'https://huggingface.co/api/models/{MODEL}/revision/{REVISION}?blobs=true', OUT / 'repository.json')
    meta = json.loads((OUT / 'repository.json').read_text(encoding='utf-8'))
    assert meta['sha'] == REVISION
    siblings = {x['rfilename']: x for x in meta['siblings']}
    assert set(MODEL_FILES) <= set(siblings)
    records = []
    for name in MODEL_FILES:
        path = OUT / 'model' / name
        record = fetch(f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}', path)
        source = siblings[name]
        data = path.read_bytes()
        assert len(data) == source['size'], name
        if source.get('lfs'):
            assert hashlib.sha256(data).hexdigest() == source['lfs']['sha256'], name
            verified = 'lfs_sha256'
        else:
            assert hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() == source['blobId'], name
            verified = 'git_blob_sha1'
        records.append(dict(record, name=name, upstream_identity=source, identity_verified=verified))
    code = []
    for name in CODE_FILES:
        path = OUT / 'transformers' / name
        record = fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{TRANSFORMERS}/{name}', path)
        if name.startswith('src/transformers/'):
            local = ROOT / '.venv-dense/Lib/site-packages' / name.removeprefix('src/')
            record['installed_identity'] = identity(local)
            record['installed_exact_match'] = local.read_bytes() == path.read_bytes()
        code.append(dict(record, name=name))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_not_read',
                  model=MODEL, model_revision=REVISION, model_last_modified=meta.get('lastModified'),
                  transformers_version='4.57.3', transformers_commit=TRANSFORMERS,
                  metadata=metadata, model_files=records, code_files=code, script=identity(Path(__file__)),
                  weights_downloaded=False, remote_code_executed=False,
                  boundary='2025 model snapshot and Transformers4.57.3; not asserted to be the 2024 training implementation.')
    with MANIFEST.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps(dict(manifest=identity(MANIFEST), model_files=len(records), code_files=len(code),
                         installed_matches=[dict(name=r['name'], matched=r['installed_exact_match'])
                                            for r in code if 'installed_exact_match' in r]), ensure_ascii=False))


if __name__ == '__main__':
    main()
