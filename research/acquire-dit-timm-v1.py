"""Snapshot installed timm and compare adopted files with the official fixed tag."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import importlib.metadata as metadata
import json
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.references/multimodal-dit/timm-1.0.22-v1'
OUT=ROOT/'research/manifests/multimodal-dit-timm-v1.json'
COMMIT='78c3724f4545c0067d0b4d2f7df6337196be01ce'
assert not DEST.exists() and not OUT.exists()
dist=metadata.distribution('timm');assert dist.version=='1.0.22'
site=Path(dist.locate_file(''))
paths=['timm/models/vision_transformer.py','timm/layers/patch_embed.py',
       'timm/layers/attention.py','timm/layers/mlp.py','timm/layers/config.py',
       'timm/layers/helpers.py','timm/layers/format.py','LICENSE']
report={'started_at':datetime.now(timezone.utc).isoformat(),'repository':'huggingface/pytorch-image-models',
        'commit':COMMIT,'tag':'v1.0.22','installed_version':dist.version,
        'scope':'acquisition only; selected current dependency, not original DiT training lock',
        'files':[],'failures':[],'requires_dist':dist.requires,'complete':False}
DEST.mkdir(parents=True)
def identity(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
for rel in paths:
    url=f'https://raw.githubusercontent.com/huggingface/pytorch-image-models/{COMMIT}/{rel}'
    try:
        with urllib.request.urlopen(url,timeout=45) as response:data=response.read(500_001)
        assert len(data)<=500_000
        p=DEST/'upstream'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        row={'source':identity(p),'url':url,'reading_state':'acquired_not_read'}
        if rel.startswith('timm/'):
            local=site/rel
            local_data=local.read_bytes()
            snapshot=DEST/'installed'/rel;snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(local_data)
            row.update(installed=identity(snapshot),installed_equal_official=local_data==data,
                       live_path=str(local))
        report['files'].append(row)
        print(json.dumps({'file':rel,'bytes':len(data),'installed_equal':row.get('installed_equal_official')},ensure_ascii=False),flush=True)
    except Exception as exc:report['failures'].append({'file':rel,'error':repr(exc)})
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
report['complete']=len(report['files'])==len(paths) and not report['failures']
report['finished_at']=datetime.now(timezone.utc).isoformat()
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'complete':report['complete'],'files':len(report['files'])}),flush=True)
