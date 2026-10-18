"""Acquire fixed CogVideoX SAT v1.0 reference text only, never model weights."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '4aebdb4b661d351f35c329d8433dfce3b3929907'
CACHE = ROOT / '.references/multimodal-video-generation/cogvideox-sat-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-video-generation-release-v1.json'
FILES = ['sat/README.md', 'sat/sample_video.py', 'sat/diffusion_video.py', 'sat/dit_video_concat.py',
         'sat/configs/cogvideox_5b.yaml', 'sat/configs/cogvideox_5b_i2v.yaml', 'sat/configs/inference.yaml',
         'sat/sgm/modules/diffusionmodules/guiders.py', 'sat/sgm/modules/diffusionmodules/sampling.py',
         'sat/sgm/modules/diffusionmodules/discretizer.py', 'sat/sgm/modules/diffusionmodules/denoiser_scaling.py',
         'sat/vae_modules/autoencoder.py', 'sat/vae_modules/cp_enc_dec.py', 'sat/vae_modules/utils.py',
         'sat/requirements.txt', 'sat/inference.sh', 'LICENSE', 'MODEL_LICENSE']


def get(url, path):
    request = urllib.request.Request(url, headers={'User-Agent': 'llm-from-zero-source-research'})
    with urllib.request.urlopen(request, timeout=40) as response:
        data = response.read(2_000_001); final_url = response.url
    if len(data) > 2_000_000: raise ValueError('text acquisition limit exceeded')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f: f.write(data)
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(), url=url, final_url=final_url)


def main():
    assert not CACHE.exists() and not MANIFEST.exists()
    CACHE.mkdir(parents=True)
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), repository='zai-org/CogVideo',
                  commit=COMMIT, tag='v1.0', source_of_selection='official later SAT README links v1.0 for original 2B/5B/I2V',
                  web_evidence=['turn857view1', 'turn858view0'], files=[], failures=[], reading_state='not_read',
                  weights_downloaded=False, code_executed=False)
    try:
        tree = get(f'https://api.github.com/repos/zai-org/CogVideo/git/trees/{COMMIT}?recursive=1', CACHE/'tree.json')
        report['tree'] = tree
        entries = {r['path']: r for r in json.loads((ROOT/tree['path']).read_bytes())['tree']}
        assert set(FILES) <= set(entries)
        def one(name):
            row = get(f'https://raw.githubusercontent.com/zai-org/CogVideo/{COMMIT}/{name}', CACHE/'code'/name)
            row.update(source_path=name, git_blob=entries[name]['sha'], lines=len((ROOT/row['path']).read_text(encoding='utf8').splitlines()))
            return row
        with ThreadPoolExecutor(max_workers=4) as pool:
            for name, future in zip(FILES, [pool.submit(one, name) for name in FILES]):
                try: report['files'].append(future.result())
                except Exception as exc: report['failures'].append(dict(path=name, error=repr(exc)))
        report['state'] = 'complete' if not report['failures'] else 'partial'
    finally:
        with MANIFEST.open('x', encoding='utf8', newline='\n') as f: f.write(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(commit=COMMIT, files=len(report['files']), failures=report['failures']), ensure_ascii=False))
    if report['failures']: raise SystemExit(1)


if __name__ == '__main__': main()
