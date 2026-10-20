from pathlib import Path
import datetime,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/research-methods/controlled-comparisons-v1'
OUT.mkdir(parents=True,exist_ok=False)
records=[]
for name,url in [
    ('nist-factorial.html','https://www.itl.nist.gov/div898/handbook/pri/section3/pri3331.htm'),
    ('nist-blocks.html','https://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm'),
    ('python-random.html','https://docs.python.org/3.13/library/random.html'),
]:
    req=urllib.request.Request(url,headers={'User-Agent':'LLM-from-zero educational source archive'})
    with urllib.request.urlopen(req,timeout=45) as response:
        data=response.read();final=response.url;status=response.status
    (OUT/name).write_bytes(data)
    records.append({'url':url,'final_url':final,'status':status,'path':(OUT/name).relative_to(ROOT).as_posix(),
        'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'state':'acquired; reading scope is separate'})
    (OUT/'acquisition.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
manifest={'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'web_documents':records,'reused_files':[]}
reused=[
    '.references/evaluation-uncertainty/bouthillier-mlsys2021/paper.pdf',
    '.references/research-methods/replication-target-v1/randomness.rst.txt',
]
for page in [2,3,4,14]:
    reused.append(f'.references/evaluation-uncertainty/bouthillier-mlsys2021/page-{page:02d}.txt')
for page in [3,4,14]:
    reused.append(f'.references/evaluation-uncertainty/bouthillier-mlsys2021/page-{page:02d}.png')
reused.append('.references/evaluation-uncertainty/bouthillier-mlsys2021/page-10.txt')
for p in reused:
    data=(ROOT/p).read_bytes()
    manifest['reused_files'].append({'path':p,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
target=ROOT/'research/manifests/controlled-comparisons-sources-v1.json'
assert not target.exists();target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'new_snapshots':len(records),'reused_identities':len(reused),'upstream_committed':False}))
