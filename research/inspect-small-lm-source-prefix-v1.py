from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'research/manifests/small-lm-project-sources-v1.json').read_bytes())
OUT=ROOT/'.references/research-methods/small-lm-project-v1/prefixes';OUT.mkdir(exist_ok=False)
records=[]
for name in ['TinyStories-train.txt','TinyStories-valid.txt']:
    url=f"https://huggingface.co/datasets/roneneldan/TinyStories/resolve/{manifest['dataset_revision']}/{name}"
    req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-format-inspection','Range':'bytes=0-65535'})
    with urllib.request.urlopen(req,timeout=40) as response:
        raw=response.read(65536);status=response.status;content_range=response.headers.get('Content-Range')
    path=OUT/(name+'.prefix');path.write_bytes(raw)
    lines=raw.decode('utf-8',errors='replace').splitlines()
    records.append({'file':name,'url':url,'status':status,'content_range':content_range,'prefix_bytes':len(raw),
                    'prefix_sha256':hashlib.sha256(raw).hexdigest(),'path':path.relative_to(ROOT).as_posix(),
                    'whole_line_endoftext_markers':sum(x.strip()=='<|endoftext|>' for x in lines),
                    'full_payload_sha_verified':False,'state':'bounded prefix format inspected, not whole dataset read'})
with (ROOT/'research/manifests/small-lm-source-prefix-v1.json').open('x',encoding='utf-8') as f:json.dump(records,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(records,ensure_ascii=False,indent=2))
