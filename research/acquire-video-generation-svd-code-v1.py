"""Acquire selected SVD source files at the observed official commit; do not execute."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'.references/multimodal-video-generation/svd-v1'
DEST = BASE/'code'
OUT = ROOT/'research/manifests/multimodal-video-generation-svd-code-v1.json'
PATHS = ['LICENSE-CODE', 'model_licenses/LICENSE-SVD', 'README.md', 'scripts/sampling/configs/svd.yaml',
         'scripts/sampling/configs/svd_image_decoder.yaml', 'scripts/sampling/simple_video_sample.py',
         'sgm/models/autoencoder.py', 'sgm/models/diffusion.py',
         'sgm/modules/autoencoding/temporal_ae.py', 'sgm/modules/autoencoding/regularizers/__init__.py',
         'sgm/modules/diffusionmodules/model.py', 'sgm/modules/diffusionmodules/denoiser_scaling.py',
         'sgm/modules/diffusionmodules/guiders.py', 'sgm/modules/encoders/modules.py',
         'sgm/modules/distributions/distributions.py']


def main():
    assert not OUT.exists() and not DEST.exists(), 'Inspect existing attempt before retry.'
    primary = json.loads((ROOT/'research/manifests/multimodal-video-generation-svd-primary-v1.json').read_bytes())
    commit = primary['repository']['commit']
    tree = {r['path']: r for r in json.loads((BASE/'tree.json').read_bytes())['tree'] if r['type']=='blob'}
    assert all(path in tree for path in PATHS)
    DEST.mkdir()
    record = dict(repository='Stability-AI/generative-models', commit=commit, acquired_at=datetime.now(timezone.utc).isoformat(),
                  scope='selected source acquisition only; no reading or execution credit', files=[], failures=[], complete=False,
                  prior_preflight_failure=dict(tool='fb2fed', error='LICENSE absent from fixed tree; assertion before directory or download',
                                               resolution='9af69e found LICENSE-CODE and model_licenses/LICENSE-SVD'))
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    try:
        for name in PATHS:
            url = f'https://raw.githubusercontent.com/Stability-AI/generative-models/{commit}/{name}'
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=30) as response:
                data = response.read(1000001)
            assert len(data) <= 1000000
            blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert blob == tree[name]['sha'], name
            path = DEST/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            record['files'].append(dict(source_path=name, path=path.relative_to(ROOT).as_posix(), url=url,
                                        bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), git_blob=blob,
                                        lines=len(data.decode('utf8').splitlines()), reading_state='not_read'))
        record['complete'] = True
    except Exception as exc:
        record['failures'].append(dict(error=repr(exc), path=name))
        raise
    finally:
        OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(commit=commit, files=[dict(path=r['source_path'], lines=r['lines']) for r in record['files']],
                          reading_state='not_read', code_executed=False), ensure_ascii=False))


if __name__ == '__main__':
    main()
