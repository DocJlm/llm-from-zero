"""Record source identity without changing shared reference snapshots.

HTTP response hashes identify the checked responses; raw HTML is not archived
here. These network requests do NOT themselves constitute reading.
"""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'research/reading/data-mixture-packing-source-identities.json'
URLS=[
    ('python-random','https://docs.python.org/3.12/library/random.html','3.12 documentation, displayed patch 3.12.14; run is 3.12.10'),
    ('torch-ce','https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.cross_entropy.html','PyTorch 2.8 archived API'),
    ('torch-sdpa','https://docs.pytorch.org/docs/2.8/generated/torch.nn.functional.scaled_dot_product_attention.html','PyTorch 2.8 archived API'),
    ('torch-install','https://pytorch.org/get-started/previous-versions/','only v2.8.0 installation section used'),
]


if __name__=='__main__':
    if OUT.exists():raise SystemExit('Source identity file exists; preserve it and create a new dated record if needed.')
    records=[]
    for name,url,version in URLS:
        req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero research; source verification'})
        with urllib.request.urlopen(req,timeout=45) as response:
            raw=response.read()
            records.append(dict(name=name,url=url,final_url=response.url,version=version,
                                response_sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
                                last_modified=response.headers.get('Last-Modified'),
                                scope='metadata only; actual selected text reading recorded separately; no claim that entire HTML was read or archived'))
    playbook=ROOT/'.references/smollm-primary/playbook-article.mdx'
    records.append(dict(name='smol-playbook',path=str(playbook.relative_to(ROOT)).replace('\\','/'),
                        repository='HuggingFaceTB/smol-training-playbook',commit='179c71bb4a1c10c8be98768dea04fbc2cfc8e9f9',
                        sha256=hashlib.sha256(playbook.read_bytes()).hexdigest(),bytes=playbook.stat().st_size,
                        scope='existing immutable local snapshot, not modified'))
    result=dict(checked_date='2026-09-20',records=records,reading='See data-mixture-packing-reading.jsonl and sources.md; hash acquisition is not reading.')
    with OUT.open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
