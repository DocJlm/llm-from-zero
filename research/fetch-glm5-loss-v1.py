"""Pinned, bounded source acquisition. No upstream code is executed."""
from pathlib import Path
import hashlib,json,urllib.request,concurrent.futures
R=Path(__file__).resolve().parents[1];M=R/'research/manifests/glm5-primary-v1.json'
m=json.loads(M.read_bytes());rev=next(x['revision'] for x in m['repositories'] if x['repository']=='THUDM/slime')
files=['slime/backends/megatron_utils/loss.py','slime/utils/ppo_utils.py','tests/test_cispo_loss.py','tests/test_policy_loss.py','LICENSE']
def fetch(f):
 p=R/'.references/glm5-primary-v1/slime'/f;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists()
 url=f'https://raw.githubusercontent.com/THUDM/slime/{rev}/{f}'
 try:
  with urllib.request.urlopen(url,timeout=45) as r:b=r.read();status=r.status
  p.write_bytes(b)
  return {'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'state_when_acquired':'not_read'}
 except Exception as e:return {'requested_path':p.relative_to(R).as_posix(),'url':url,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(fetch,files):m['sources'].append(row)
M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(m['sources'][-len(files):],ensure_ascii=False))
