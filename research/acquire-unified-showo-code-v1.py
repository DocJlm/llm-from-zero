"""Freeze selected original Show-o source files, no weights or dataset downloads."""
from pathlib import Path
from datetime import datetime, timezone
import json
import hashlib
import requests

R=Path(__file__).resolve().parents[1]
DEST=R/'.references/multimodal-unified/showo-original-code'
OUT=R/'research/manifests/multimodal-unified-showo-code-v1.json'
SHA='c17244dacbba21e1c40be24bb257298c4f6dee28'
FILES=['README.md','LICENSE','requirements.txt','models/modeling_showo.py','models/sampling.py',
       'models/phi.py','models/training_utils.py','training/prompting_utils.py',
       'training/omni_attention.py','training/train.py','inference_t2i.py',
       'configs/showo_demo.yaml','configs/showo_demo_512x512.yaml',
       'configs/showo_pretraining_stage1.yaml','configs/showo_pretraining_stage2.yaml',
       'configs/showo_instruction_tuning_2_512x512.yaml']
assert not OUT.exists()
tree=json.loads((DEST/'tree.json').read_text(encoding='utf8'))
assert tree['sha']==SHA and not tree['truncated']
entries={x['path']:x for x in tree['tree']}
def ident(p):
 b=p.read_bytes();return dict(path=p.relative_to(R).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
record=dict(repository='showlab/Show-o',commit=SHA,commit_date='2025-01-23',
            selection='Original Show-o after December omni-attention fix and ICLR acceptance; before Show-o2. Not claimed exact v7 training environment.',
            tree=ident(DEST/'tree.json'),started_at=datetime.now(timezone.utc).isoformat(),
            state='acquiring',reading_state='not_read',files=[],weights_downloaded=False)
try:
 for name in FILES:
  p=DEST/name;assert not p.exists()
  url=f'https://raw.githubusercontent.com/showlab/Show-o/{SHA}/{name}'
  r=requests.get(url,timeout=45);r.raise_for_status();b=r.content
  blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert blob==entries[name]['sha']
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  record['files'].append(dict(**ident(p),repository_path=name,url=url,git_blob_sha=blob,lines=len(b.decode('utf8').splitlines()),reading_state='not_read'))
 record.update(state='acquired',finished_at=datetime.now(timezone.utc).isoformat())
except Exception as error:
 record.update(state='failed',error=repr(error));raise
finally:
 OUT.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps(dict(state=record['state'],files=len(record['files']))))
