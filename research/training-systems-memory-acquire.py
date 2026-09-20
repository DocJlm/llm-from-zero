"""Download a bounded official PyTorch2.8 source/document snapshot; imports no torch."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import re
from pathlib import Path
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.references/training-systems-memory'
MANIFEST=ROOT/'research/reading/training-systems-memory-acquisition.json'

def fetch(url):
    with urlopen(Request(url,headers={'User-Agent':'llm-from-zero-source-research/1.0'}),timeout=45) as response:
        return response.read(),response.geturl()

def save(relative,url):
    raw,final=fetch(url);path=CACHE/relative;path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as out:out.write(raw)
    return {'path':path.relative_to(ROOT).as_posix(),'url':url,'final_url':final,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'lines':len(raw.splitlines()),'reading_status':'acquired_not_read'}

def main():
    if MANIFEST.exists():raise FileExistsError(MANIFEST)
    CACHE.mkdir(parents=True,exist_ok=True)
    release=CACHE/'release-v2.8.0.html';raw=release.read_bytes()
    links=sorted(set(re.findall(rb'/pytorch/pytorch/commit/([a-f0-9]{40})',raw)))
    if links!=[b'ba56102387ef21a3b04b357e5b183d48f0afefc7']:raise ValueError(links)
    commit=links[0].decode()
    entries=[{'path':release.relative_to(ROOT).as_posix(),'url':'https://github.com/pytorch/pytorch/releases/tag/v2.8.0','bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'reading_status':'release tag-to-commit link only'}]
    entries.append(save('commit.html',f'https://github.com/pytorch/pytorch/commit/{commit}'))
    sources=['docs/source/notes/autograd.rst','docs/source/tensor_view.rst','docs/source/notes/cuda.rst','docs/source/torch_cuda_memory.rst',
             'torch/optim/adamw.py','torch/optim/adam.py','torch/optim/optimizer.py','torch/cuda/memory.py','torch/autograd/__init__.py']
    documents=['notes/autograd.html','tensor_view.html','notes/cuda.html','torch_cuda_memory.html','generated/torch.Tensor.detach.html','generated/torch.Tensor.backward.html']
    jobs=[(f'source/{name}',f'https://raw.githubusercontent.com/pytorch/pytorch/{commit}/{name}') for name in sources]
    jobs += [(f'web/{name}',f'https://docs.pytorch.org/docs/2.8/{name}') for name in documents]
    errors=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures=[(rel,url,pool.submit(save,rel,url)) for rel,url in jobs]
        for rel,url,future in futures:
            try:entries.append(future.result())
            except Exception as exc:errors.append({'relative':rel,'url':url,'error':repr(exc)})
    report={'created_utc':datetime.now(timezone.utc).isoformat(),'repo':'pytorch/pytorch','tag':'v2.8.0','commit':commit,
        'scope':'Acquisition only. Exact reading ranges will be recorded separately. No torch import, installation, model, training or GPU.',
        'sources':entries,'errors':errors}
    with MANIFEST.open('x',encoding='utf8') as out:json.dump(report,out,ensure_ascii=False,indent=2);out.write('\n')
    print(json.dumps({'commit':commit,'acquired':len(entries),'errors':errors},ensure_ascii=False))

if __name__=='__main__':main()
