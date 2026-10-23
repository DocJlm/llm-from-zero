from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/140-sparse-blocks';L=R/'labs/140-sparse-blocks'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=json.loads((D/'published-assets.json').read_bytes());assert len(rows)==37
for x in rows:
    p=R/x['path'];assert sha(p)==x['sha256'] and p.stat().st_size==x['bytes']
    if not x['original'].startswith('generated'):assert p.read_bytes()==(R/x['original']).read_bytes()
checks=(A/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines();assert len(checks)==36
for line in checks:
    digest,name=line.split('  ');assert Path(name).name==name and sha(A/name)==digest
with zipfile.ZipFile(A/'sparse-blocks-v2.zip') as z:
    assert len(z.namelist())==31 and z.testzip() is None
    for n in z.namelist():assert n.startswith('140-sparse-blocks/') and z.read(n)==(L/n.removeprefix('140-sparse-blocks/')).read_bytes()
for x in json.loads((D/'lab140-before.json').read_bytes()):assert sha(R/x['path'])==x['sha256']
old=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1','minimax-m2-followups-v1','minimax-m3-primary-v1','sparse-block-lab-v1']:
    refs=json.loads((R/'research'/batch/'cache-file-index.json').read_bytes())
    for x in refs:assert sha(R/x['path'])==x['sha256']
    old.append({'batch':batch,'files_unchanged':len(refs)})
assert sum(x['files_unchanged'] for x in old)==946
result={'passed':True,'assets':37,'checksums':36,'ZIP_members_equal_original':31,'lab140_files_unchanged':36,'old_cache':old,'new_upstream_read_credit':0,'new_model_runs':0,'package_sha256':sha(A/'sparse-blocks-v2.zip')}
(D/'asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'passed':True,'assets':37,'checksums':36,'old_cache':946}))
