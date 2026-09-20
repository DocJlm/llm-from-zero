"""Pin the dependency versions actually named by qlora requirements; source only."""
from pathlib import Path
import urllib.request
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
sources = [
    ('huggingface/peft', '0769587a3cd80ad2ae508cc06efbf54ddca821b3', 'v0.4.0',
     ['src/peft/tuners/lora.py', 'src/peft/utils/other.py', 'LICENSE']),
    ('bitsandbytes-foundation/bitsandbytes', '817bdf632529329bb5ba73260e8bdbe22bb9e9d2', '0.40.0',
     ['bitsandbytes/functional.py', 'bitsandbytes/nn/modules.py',
      'bitsandbytes/autograd/_functions.py', 'bitsandbytes/optim/optimizer.py',
      'bitsandbytes/optim/adamw.py', 'csrc/kernels.cu', 'LICENSE']),
]
for repo, commit, tag, files in sources:
    folder = ROOT/'.references/adaptation-primary'/repo
    folder.mkdir(parents=True, exist_ok=True)
    records=[]
    for name in files:
        url=f'https://raw.githubusercontent.com/{repo}/{commit}/{name}'
        request=urllib.request.Request(url, headers={'User-Agent':'llm-from-zero-source-research'})
        data=urllib.request.urlopen(request,timeout=60).read()
        path=folder/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as handle:
            handle.write(data)
        records.append(dict(path=path.relative_to(ROOT).as_posix(),upstream_path=name,url=url,
                            bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),status='acquired_not_read'))
    path=ROOT/f'research/manifests/adaptation-primary-{repo.replace("/","--")}.json'
    path.write_text(json.dumps(dict(repository=repo,commit=commit,tag=tag,obtained_at='2026-09-20',
                        reason='Pinned dependency in artidoro/qlora requirements, selected implementation verification only',
                        files=records),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(repo,len(records),flush=True)
