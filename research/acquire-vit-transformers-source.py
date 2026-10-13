"""Preserve installed source and compare it with a resolved upstream release.

No model imports, weights, environment changes, or execution of upstream code.
Acquisition does not constitute reading; record adopted ranges separately.
"""
from datetime import datetime, timezone
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-vit/transformers-4.57.3-v1'
PACKAGE = ROOT / '.venv-dense/Lib/site-packages/transformers'
FILES = [
    'models/vit/configuration_vit.py',
    'models/vit/image_processing_vit.py',
    'models/vit/image_processing_vit_fast.py',
    'models/vit/modeling_vit.py',
    'image_processing_utils.py', 'image_transforms.py', 'image_utils.py',
    'integrations/sdpa_attention.py',
]


def fetch(url):
    with urlopen(Request(url, headers={'User-Agent': 'llm-from-zero-source-research/1.0'}), timeout=35) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise RuntimeError('source byte limit exceeded')
        return data, {'url': url, 'effective_url': response.url, 'http_status': response.status}


def save(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                lines=len(raw.decode('utf-8').splitlines()))


def main():
    if OUT.exists():
        raise RuntimeError('preserve existing acquisition')
    tag_raw, tag_request = fetch('https://api.github.com/repos/huggingface/transformers/git/ref/tags/v4.57.3')
    tag_identity = save(OUT / 'tag.json', tag_raw)
    obj = json.loads(tag_raw)['object']
    tag_chain = []
    while obj['type'] == 'tag':
        raw, request = fetch(obj['url'])
        identity = save(OUT / f"tag-{obj['sha']}.json", raw)
        tag_chain.append(dict(request=request, identity=identity))
        obj = json.loads(raw)['object']
    if obj['type'] != 'commit':
        raise RuntimeError('release does not resolve to a commit')
    commit = obj['sha']
    records = []
    for name in FILES:
        local = (PACKAGE / name).read_bytes()
        local_identity = save(OUT / 'installed' / name, local)
        upstream, request = fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/src/transformers/{name}')
        upstream_identity = save(OUT / 'upstream' / name, upstream)
        records.append(dict(relative_path=name, installed=local_identity, upstream=upstream_identity,
                            request=request, byte_identical=local == upstream, reading_status='not_read_by_acquisition'))
    license_raw, license_request = fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/LICENSE')
    license_identity = save(OUT / 'LICENSE', license_raw)
    versions = {}
    for name in ['torch', 'transformers', 'numpy', 'huggingface-hub', 'safetensors', 'Pillow', 'torchvision']:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    result = dict(captured_utc=datetime.now(timezone.utc).isoformat(), package_versions=versions,
                  tag='v4.57.3', commit=commit, tag_identity=tag_identity, tag_request=tag_request,
                  tag_chain=tag_chain, files=records, license=dict(identity=license_identity, request=license_request),
                  all_installed_match_upstream=all(r['byte_identical'] for r in records),
                  model_imported=False, model_executed=False, weights_downloaded=False,
                  scope='eight source snapshots; acquisition is not reading or runtime validation')
    with (ROOT / 'research/manifests/multimodal-vit-transformers-4.57.3-v1.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(dict(commit=commit, files=len(records), all_installed_match_upstream=result['all_installed_match_upstream'],
                          package_versions=versions), ensure_ascii=False))


if __name__ == '__main__':
    main()
