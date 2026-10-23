"""Assemble CPU core, neural training and online search without any weights."""
from pathlib import Path
import json,hashlib,zipfile,shutil,sys,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population';N=L/'neural';sys.path.insert(0,str(N))
from online_common import FILES,online_identity
from runtime import source_identity
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,value):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
evidence=N/'online-smoke-evidence';evidence.mkdir(exist_ok=False)
for name in ['patch3','rank3']:shutil.copyfile(R/'tmp/proof144-online-v2'/name/'training.json',evidence/(name+'.json'))
shutil.copyfile(D/'live-boundaries.json',evidence/'live-boundaries.json')
base=json.loads((R/'research/proof-population-neural-v1/package-manifest-v2.json').read_text(encoding='utf8'));files={L/row['path'] for row in base['files']}|{N/name for name in FILES+['check-online.py','ONLINE.md']}
dirs=['configs','online-role-data-v2','online-contract-check-v2','online-full-v2','online-paused-v2','online-resumed-v2','online-replay-v2','online-evaluation-v2','online-budget-run-v2','online-family-test-v2','online-family-unseen-v2','online-family-test-evaluation-v2','online-family-unseen-evaluation-v2','online-smoke-evidence']
files|={p for directory in dirs for p in (N/directory).rglob('*') if p.is_file()};files=sorted(files)
assert all(p.suffix in {'.py','.md','.txt','.json','.jsonl'} for p in files)
for name in ['README.md','ONLINE.md']:
 content=(N/name).read_text(encoding='utf8');assert len(re.findall(r'^## ',content,re.M))==8 and content.count('<details>')==6
 for link in re.findall(r'\]\(([^)]+)\)',content):
  if not link.startswith('http'):assert (N/link).is_file(),link
manifest={'edition':'Lab144 CPU core,neural training andonline search; formal integration pending; GPU online/role adapters are design-only','training_source_sha256':source_identity(),'online_source_sha256':online_identity(),'files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]}
archive=D/'lab144-online-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,data in [(p.relative_to(L).as_posix(),p.read_bytes()) for p in files]+[('PACKAGE-MANIFEST.json',(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())]:
  info=zipfile.ZipInfo(name,(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,data,compresslevel=9)
write(D/'package-manifest.json',manifest);write(D/'package-check.json',{'passed':True,'members':len(files)+1,'bytes':archive.stat().st_size,'sha256':sha(archive),'training_source_sha256':source_identity(),'online_source_sha256':online_identity(),'contains_weights':False,'historical_online_v1_results_excluded':True,'scope':'Packaging only; outside execution recorded separately'})
print({'members':len(files)+1,'bytes':archive.stat().st_size,'source':online_identity()})
