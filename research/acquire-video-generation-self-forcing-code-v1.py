"""Download selected official Self Forcing source, verify blobs, give no reading credit."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'.references/multimodal-video-generation/self-forcing-v2'
DEST = BASE/'code'
OUT = ROOT/'research/manifests/multimodal-video-generation-self-forcing-code-v1.json'
PATHS = ['LICENSE','README.md','configs/self_forcing_dmd.yaml','configs/default_config.yaml',
         'pipeline/self_forcing_training.py','pipeline/causal_inference.py',
         'utils/scheduler.py','utils/wan_wrapper.py','wan/modules/causal_model.py']


def main():
    assert not OUT.exists() and not DEST.exists(), 'Inspect prior attempt before retry.'
    primary = json.loads((ROOT/'research/manifests/multimodal-video-generation-self-forcing-primary-v1.json').read_bytes())
    repo, commit = primary['repository']['name'], primary['repository']['commit']
    tree = {r['path']: r for r in json.loads((BASE/'tree.json').read_bytes())['tree'] if r['type']=='blob'}
    assert all(p in tree for p in PATHS)
    DEST.mkdir()
    record = dict(repository=repo, commit=commit, acquired_at=datetime.now(timezone.utc).isoformat(),
                  scope='selected source acquisition, not reading or execution', files=[], failures=[], complete=False)
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    name = None
    try:
        for name in PATHS:
            url = f'https://raw.githubusercontent.com/{repo}/{commit}/{name}'
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=30) as response:
                data = response.read(1000001)
            assert len(data) <= 1000000
            blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert blob == tree[name]['sha'], name
            path = DEST/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
            record['files'].append(dict(source_path=name, path=path.relative_to(ROOT).as_posix(), url=url,
                bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), git_blob=blob,
                lines=len(data.decode('utf8').splitlines()), reading_state='not_read'))
        record['complete'] = True
    except Exception as exc:
        record['failures'].append(dict(error=repr(exc), source_path=name)); raise
    finally:
        OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps(dict(commit=commit, files=[dict(path=r['source_path'],lines=r['lines']) for r in record['files']],
                          code_executed=False), ensure_ascii=False))


if __name__=='__main__': main()
