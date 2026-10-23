"""Build a deterministic CPU-core-only archive; no neural completion implied."""
from pathlib import Path
import hashlib,json,re,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
source=hashlib.sha256(canonical({p.name:sha(p) for p in sorted(L.glob('*.py'))}).encode()).hexdigest()
assert source=='bb3966427b907c94879db1710f4632ac254be1517633dd298c46cff6b6d6240f'
full=L/'search-full-v1';resumed=L/'search-resumed-v1'
comparisons=[]
for name in ['checkpoint.json','results.json']:
 assert (full/name).read_bytes()==(resumed/name).read_bytes()
 comparisons.append({'name':name,'sha256':sha(full/name),'bytes':(full/name).stat().st_size})
for p in L.glob('search-*/checkpoint.json'):
 assert json.loads(p.read_text(encoding='utf8'))['payload']['source_sha256']==source,p
readme=(L/'README.md').read_text(encoding='utf8');design=(L/'training-design.md').read_text(encoding='utf8')
assert len(re.findall(r'^## ',readme,re.M))==8 and readme.count('<details>')==6
assert len(re.findall(r'^## ',design,re.M))==8
for target in re.findall(r'\]\(([^)]+)\)',readme):assert (L/target).is_file(),target
dirs=['configs','data-v2','core-check-v2','data-check-v1','reference-v1','environment-v1','budget-v1','search-small-v1','evaluation-v1','search-full-v1','search-paused-v1','search-resumed-v1','evaluation-style-v1','search-family-test-v1','search-family-unseen-v1','evaluation-family-test-v1','evaluation-family-unseen-v1']
files=sorted(list(L.glob('*.py'))+list(L.glob('*.md'))+[p for d in dirs for p in (L/d).rglob('*') if p.is_file()])
assert len(list(L.glob('*.py')))==16
assert all(p.suffix in {'.py','.md','.json','.jsonl'} for p in files)
manifest={'edition':'CPU standard-library core only; neural stages and formal website pending','source_sha256':source,'python_for_recorded_checkpoints':'3.13.7','historical_exclusions':['data-v1: failed initial generation, empty directory','core-check-v1: historical code identity before four utilities were added'],'files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]}
manifest_bytes=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
archive=D/'lab144-core-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for name,data in [(p.relative_to(L).as_posix(),p.read_bytes()) for p in files]+[('PACKAGE-MANIFEST.json',manifest_bytes)]:
  i=zipfile.ZipInfo(name,date_time=(2026,10,23,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,data,compresslevel=9)
write(D/'package-manifest.json',manifest)
write(D/'package-check.json',{'passed':True,'file':archive.relative_to(R).as_posix(),'sha256':sha(archive),'bytes':archive.stat().st_size,'members':len(files)+1,'payload_members':len(files),'original_uncompressed_bytes':sum(p.stat().st_size for p in files),'source_sha256':source,'CLI_full_vs_resumed_identical':comparisons,'readme_sections':8,'readme_answers':6,'training_design_sections':8,'scope':'Packaging and local-byte checks only; external execution recorded separately'})
print({'members':len(files)+1,'bytes':archive.stat().st_size,'source':source,'full_vs_resumed':'identical'})
