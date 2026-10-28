from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import datetime,hashlib,json,requests
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
specs=[]
for repo,rev,paths in [
 ('mistralai/mistral-common','df71fdd07de23091c9fd1c57f91d6d8ae54479be',['src/mistral_common/tokens/tokenizers/image.py','src/mistral_common/tokens/tokenizers/mistral.py','src/mistral_common/tokens/tokenizers/tekken.py','src/mistral_common/tokens/tokenizers/multimodal.py']),
 ('vllm-project/vllm','5df63a7203cdb9328d824a27b682e77c7b9928be',['vllm/model_executor/layers/mla.py','vllm/model_executor/layers/rotary_embedding/__init__.py','vllm/model_executor/layers/rotary_embedding/base.py','vllm/model_executor/layers/rotary_embedding/common.py','vllm/model_executor/layers/rotary_embedding/deepseek_scaling_rope.py','vllm/model_executor/layers/rotary_embedding/yarn_scaling_rope.py','vllm/model_executor/models/pixtral.py','vllm/model_executor/models/registry.py','vllm/model_executor/models/llama.py','vllm/v1/spec_decode/eagle.py'])
]:
 for path in paths:specs.append((repo,rev,path))
def fetch(spec):
 repo,rev,path=spec;url=f'https://raw.githubusercontent.com/{repo}/{rev}/{path}'
 s=requests.Session();s.trust_env=False;s.proxies={'http':'http://127.0.0.1:7897','https':'http://127.0.0.1:7897'}
 r=s.get(url,timeout=55);r.raise_for_status();b=r.content;assert len(b)<800000
 p=S/repo.split('/')[1]/path;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 return dict(repository=repo,revision=rev,repository_path=path,path=p.relative_to(R).as_posix(),url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),lines=len(b.decode('utf8').splitlines()),retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),state_at_acquisition='unread')
with ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,specs))
(D/'acquired.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps({'files':len(rows),'lines':sum(x['lines'] for x in rows),'reading_credit':0}))
