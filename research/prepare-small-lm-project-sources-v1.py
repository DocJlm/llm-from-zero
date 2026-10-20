from pathlib import Path
import datetime,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/small-lm-project-v1';OUT.mkdir(parents=True,exist_ok=False)
records=[]
def fetch(name,url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=40) as response:
        raw=response.read();status=response.status;final=response.url
    path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    item={'path':path.relative_to(ROOT).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
          'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'state':'acquired_not_automatically_read'}
    records.append(item);return raw
hf=json.loads(fetch('tinystories-api.json','https://huggingface.co/api/datasets/roneneldan/TinyStories'))
hf_revision=hf['sha']
fetch('tinystories-README.md',f'https://huggingface.co/datasets/roneneldan/TinyStories/raw/{hf_revision}/README.md')
tree=json.loads(fetch('tinystories-tree.json',f'https://huggingface.co/api/datasets/roneneldan/TinyStories/tree/{hf_revision}?recursive=false&expand=false'))
gh=json.loads(fetch('nanogpt-commit.json','https://api.github.com/repos/karpathy/nanoGPT/commits/master'))
gh_revision=gh['sha']
for name in ['train.py','model.py','LICENSE','data/shakespeare_char/prepare.py']:
    fetch('nanogpt/'+name,f'https://raw.githubusercontent.com/karpathy/nanoGPT/{gh_revision}/{name}')
manifest={'dataset_revision':hf_revision,'nanogpt_revision':gh_revision,'files':records,'dataset_payload_downloaded':False,
          'candidate_dataset_files':[x for x in tree if x.get('path') in ['TinyStories-train.txt','TinyStories-valid.txt','TinyStoriesV2-GPT4-train.txt']],
          'scope':'metadata, dataset card and selected source files; no pretrained weights, full dataset, upstream execution or automatic reading credit'}
with (ROOT/'research/manifests/small-lm-project-sources-v1.json').open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'dataset_revision':hf_revision,'nanogpt_revision':gh_revision,'source_files':len(records),'dataset_payload_downloaded':False,
                  'candidate_files':[{k:x[k] for k in ['path','size','lfs'] if k in x} for x in manifest['candidate_dataset_files']]},ensure_ascii=False))
