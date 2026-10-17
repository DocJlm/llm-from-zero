"""Cache selected official source files at an already pinned Git tree; no execution."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.references/multimodal-video/timesformer-code-v1'
OUT = ROOT / 'research/manifests/multimodal-video-timesformer-code-v1.json'
FILES = ['README.md', 'LICENSE', 'timesformer/models/vit.py',
         'timesformer/models/helpers.py', 'timesformer/models/vit_utils.py',
         'timesformer/models/losses.py', 'timesformer/models/build.py',
         'timesformer/datasets/kinetics.py', 'timesformer/datasets/loader.py',
         'timesformer/datasets/decoder.py', 'timesformer/datasets/utils.py',
         'timesformer/datasets/transform.py', 'timesformer/config/defaults.py',
         'timesformer/utils/meters.py', 'tools/train_net.py', 'tools/test_net.py',
         'tools/run_net.py', 'configs/Kinetics/TimeSformer_divST_8x32_224.yaml',
         'configs/Kinetics/TimeSformer_divST_8x32_224_4gpus.yaml',
         'configs/Kinetics/TimeSformer_divST_8x32_224_TEST.yaml',
         'configs/Kinetics/TimeSformer_divST_16x16_448.yaml',
         'configs/Kinetics/TimeSformer_divST_96x4_224.yaml']


def identity(p):
    b = p.read_bytes()
    return {'path': p.relative_to(ROOT).as_posix(), 'bytes': len(b),
            'sha256': hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists() or (DEST/'source').exists():
        raise SystemExit('Preserve the first acquisition; inspect its manifest.')
    commit = json.loads((DEST/'commit.json').read_bytes())
    tree = json.loads((DEST/'tree.json').read_bytes())
    assert commit['sha'] == 'a5ef29a7b7264baff199a30b3306ac27de901133'
    assert not tree['truncated']
    entries = {x['path']:x for x in tree['tree'] if x['type']=='blob'}
    assert all(x in entries for x in FILES)
    opener = build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    result = {'repository':'https://github.com/facebookresearch/TimeSformer',
              'commit':commit['sha'],'commit_date':commit['commit']['committer']['date'],
              'acquired_at':datetime.now(timezone.utc).isoformat(),
              'metadata':[identity(DEST/'commit.json'),identity(DEST/'tree.json')],
              'files':[],'scope':'Selected source snapshot, not reading or execution',
              'models_or_dependencies_downloaded':False,'complete':False}
    for name in FILES:
        url = f'https://raw.githubusercontent.com/facebookresearch/TimeSformer/{commit["sha"]}/{name}'
        p = DEST/'source'/name
        try:
            with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-reader'}),timeout=35) as r:
                data = r.read()
            actual_blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert actual_blob == entries[name]['sha'],name
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            result['files'].append({'upstream_path':name,'url':url,**identity(p),
                                    'git_blob_sha1':actual_blob,'lines':len(data.decode('utf8').splitlines()),
                                    'reading_state':'not_read'})
        except Exception as exc:
            result['failed_attempt']={'upstream_path':name,'error':repr(exc)}
            raise
        finally:
            OUT.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    result['complete']=True
    OUT.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'commit':result['commit'],'source_files':len(result['files']),
                      'lines':sum(x['lines'] for x in result['files']),'read':False,'executed':False}))


if __name__ == '__main__':
    main()
