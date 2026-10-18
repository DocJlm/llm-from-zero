"""Acquire the dependency definitions reached from SVD temporal decoding."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'.references/multimodal-video-generation/svd-v1'
OUT = ROOT/'research/manifests/multimodal-video-generation-svd-support-v1.json'
NAMES = ['sgm/modules/diffusionmodules/openaimodel.py', 'sgm/modules/diffusionmodules/util.py', 'sgm/util.py']


def main():
    assert not OUT.exists()
    primary = json.loads((ROOT/'research/manifests/multimodal-video-generation-svd-primary-v1.json').read_bytes())
    commit = primary['repository']['commit']
    tree = {r['path']: r for r in json.loads((BASE/'tree.json').read_bytes())['tree'] if r['type']=='blob'}
    opener = build_opener(ProxyHandler({'https': 'http://127.0.0.1:7897'}))
    record = dict(commit=commit, scope='dependency acquisition only, no reading or runtime credit', files=[], failures=[])
    try:
        for name in NAMES:
            path = BASE/'code'/name
            assert name in tree and not path.exists()
            url = f'https://raw.githubusercontent.com/Stability-AI/generative-models/{commit}/{name}'
            with opener.open(Request(url, headers={'User-Agent': 'llm-from-zero-primary-reader'}), timeout=30) as response:
                data = response.read(1000001)
            assert len(data) <= 1000000
            assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest() == tree[name]['sha']
            path.write_bytes(data)
            record['files'].append(dict(source_path=name, path=path.relative_to(ROOT).as_posix(), url=url,
                                        bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                                        git_blob=tree[name]['sha'], lines=len(data.decode('utf8').splitlines()), reading_state='not_read'))
    except Exception as exc:
        record['failures'].append(dict(path=name, error=repr(exc)))
        raise
    finally:
        OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(json.dumps([dict(path=r['source_path'], lines=r['lines']) for r in record['files']]))


if __name__ == '__main__':
    main()
