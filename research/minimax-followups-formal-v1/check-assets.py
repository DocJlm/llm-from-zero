from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;A=R/'docs/public/labs/139-workflow-selection';L=R/'labs/139-workflow-selection'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
rows=json.loads((D/'published-assets.json').read_bytes());assert len(rows)==59
for x in rows:
 p=R/x['path'];assert sha(p)==x['sha256'] and p.stat().st_size==x['bytes']
 if not x['original'].startswith('generated'):assert p.read_bytes()==(R/x['original']).read_bytes()
checks=(A/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines();assert len(checks)==58
for line in checks:
 digest,name=line.split('  ');assert Path(name).name==name and sha(A/name)==digest
with zipfile.ZipFile(A/'workflow-selection-v1.zip') as z:
 assert len(z.namelist())==56 and z.testzip() is None
 for n in z.namelist():assert z.read(n)==(L/n).read_bytes()
for x in json.loads((D/'lab139-before.json').read_bytes()):assert sha(R/x['path'])==x['sha256']
old=[]
for batch in ['minimax01-primary-v1','minimax-m1-primary-v1','minimax-m2-primary-v1','minimax-m2-code-v1','minimax-m2-followups-v1']:
 refs=json.loads((R/'research'/batch/'cache-file-index.json').read_bytes())
 for x in refs:assert sha(R/x['path'])==x['sha256']
 old.append({'batch':batch,'files_unchanged':len(refs)})
assert sum(x['files_unchanged'] for x in old)==739
out={'passed':True,'assets':59,'checksums':58,'ZIP_members_byte_equal':56,'original_lab139_files_unchanged':57,'old_upstream_caches':old,'new_upstream_read_credit':0,'package_sha256':sha(A/'workflow-selection-v1.zip')}
(D/'asset-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(out))
