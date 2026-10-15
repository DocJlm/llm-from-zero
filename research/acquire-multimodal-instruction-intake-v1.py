"""Acquire selected primary source metadata/text only; no weights or dataset rows."""
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / '.references/multimodal-instruction/intake-v1'
OUT = ROOT / 'research/manifests/multimodal-instruction-intake-v1.json'
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({
    'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'}))


def identity(path):
    data = path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    assert not OUT.exists()
    metadata = json.loads((BASE / 'acquisition.json').read_text(encoding='utf-8'))
    records = []

    def fetch(url, destination, blob=None):
        path = BASE / destination
        assert not path.exists(), str(path)
        request = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-source-verification'})
        with OPENER.open(request, timeout=45) as response:
            data = response.read(20_000_001)
            assert len(data) <= 20_000_000
            status, effective = response.status, response.url
        if blob:
            assert hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() == blob
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        records.append(dict(url=url, effective_url=effective, http_status=status,
                            identity=identity(path), git_blob_sha1=blob,
                            acquired_utc=datetime.now(timezone.utc).isoformat(), reading_status='acquired_not_read'))

    cauldron = json.loads((BASE / 'cauldron-api.json').read_text(encoding='utf-8'))
    qwen = json.loads((BASE / 'qwen25-api.json').read_text(encoding='utf-8'))
    obelics = json.loads((BASE / 'obelics-api.json').read_text(encoding='utf-8'))
    for api, repo_type, repo_id, folder, names in [
        (cauldron, 'datasets/', 'HuggingFaceM4/the_cauldron', 'cauldron', ['README.md']),
        (qwen, '', 'Qwen/Qwen2.5-VL-3B-Instruct', 'qwen25', [
            'README.md', 'LICENSE', 'config.json', 'preprocessor_config.json', 'chat_template.json',
            'tokenizer.json', 'tokenizer_config.json', 'vocab.json', 'merges.txt']),
    ]:
        files = {item['rfilename']: item for item in api['siblings']}
        for name in names:
            info = files[name]
            assert 'lfs' not in info, 'Only small Git-tracked files are adopted.'
            fetch(f'https://huggingface.co/{repo_type}{repo_id}/resolve/{api["sha"]}/{name}',
                  f'{folder}/{name}', info['blobId'])
    fetch(f'https://raw.githubusercontent.com/huggingface/OBELICS/{obelics["sha"]}/README.md', 'obelics/README.md')
    commit = '47b0e478f324b54f177ea7998a0791870fdd0324'
    for path in ['src/transformers/models/qwen2_5_vl/processing_qwen2_5_vl.py',
                 'docs/source/en/model_doc/qwen2_5_vl.md']:
        fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/{path}',
              'transformers/' + Path(path).name)
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(), status='acquired_not_read',
                   cauldron_revision=cauldron['sha'], obelics_revision=obelics['sha'], qwen25_revision=qwen['sha'],
                   transformers_version='4.57.3', transformers_commit=commit, metadata=metadata, records=records,
                   dataset_rows_downloaded=0, model_weights_downloaded=0, model_execution=False,
                   scope='Primary dataset cards, processor metadata, one source file and one documentation file; not dataset/paper/full-library reading.',
                   script=identity(Path(__file__).resolve()))
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(files=len(records), bytes=sum(x['identity']['bytes'] for x in records), manifest=identity(OUT))))


if __name__ == '__main__':
    main()
