"""Cache selected official VideoMAE source at a fixed commit without execution."""
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from datetime import datetime, timezone
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-video/videomae-code-v1'
OUT=ROOT/'research/manifests/multimodal-video-videomae-code-v1.json'
COMMIT='14ef8d856287c94ef1f985fe30f958eb4ec2c55d'
FILES=['masking_generator.py','engine_for_pretraining.py','modeling_pretrain.py',
       'modeling_finetune.py','datasets.py','run_mae_pretraining.py',
       'engine_for_finetuning.py','run_videomae_vis.py','transforms.py',
       'PRETRAIN.md','FINETUNE.md','README.md','LICENSE','NOTICE.md']


def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    if OUT.exists() or (DEST/'source').exists():raise SystemExit('Prior snapshot refused; inspect original attempt.')
    c=json.loads((DEST/'commit.json').read_bytes());t=json.loads((DEST/'tree.json').read_bytes())
    assert c['sha']==COMMIT and not t['truncated']
    tree={x['path']:x for x in t['tree'] if x['type']=='blob'}
    assert all(name in tree for name in FILES)
    opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
    record={'repository':'https://github.com/MCG-NJU/VideoMAE','commit':COMMIT,
      'commit_date':c['commit']['committer']['date'],'acquired_at':datetime.now(timezone.utc).isoformat(),
      'metadata':[identity(DEST/'commit.json'),identity(DEST/'tree.json')],
      'files':[],'complete':False,'scope':'Source snapshot only; no weights, installs or code execution'}
    for name in FILES:
        url=f'https://raw.githubusercontent.com/MCG-NJU/VideoMAE/{COMMIT}/{name}';p=DEST/'source'/name
        try:
            with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-primary-reader'}),timeout=35) as r:b=r.read()
            blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
            assert blob==tree[name]['sha'],name
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            record['files'].append({'upstream_path':name,'url':url,**identity(p),'git_blob_sha1':blob,
                                     'lines':len(b.decode('utf8').splitlines()),'reading_state':'not_read'})
        except Exception as exc:
            record['failed_attempt']={'upstream_path':name,'error':repr(exc)};raise
        finally:
            OUT.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    record['complete']=True;OUT.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    print(json.dumps({'files':len(record['files']),'lines':sum(x['lines'] for x in record['files']),
                      'read':False,'executed':False,'commit':COMMIT}))


if __name__=='__main__':main()
