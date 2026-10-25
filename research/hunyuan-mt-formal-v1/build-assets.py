from pathlib import Path
import hashlib,json,shutil,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';A=R/'docs/public/labs/156-reservation-translation'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def save(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
assert not A.exists();A.mkdir(parents=True)
prefixes=['data-v2/','prepared-v2/','interventions-v1/','scorer-package-v2/','fusion-data-v1/','ptq-v1/','plans/cpu-full-v1/','plans/fusion-full-v2/','plans/ptq-full-v1/',
 'runs/fusion-v1/continuous/','runs/fusion-eval-v1/','runs/ptq-evaluation-v2/','runs/ptq-probes-v1/']
prefixes += ['runs/core-v2/'+name+'-continuous/' for name in ['teacher','sft','doff','don']]
members=[];blobs={}
for p in sorted(L.rglob('*')):
 if not p.is_file() or '__pycache__' in p.parts or p.name=='checkpoint.pt':continue
 rel=p.relative_to(L).as_posix()
 if (p.parent==L and p.suffix=='.py') or rel.startswith(tuple(prefixes)) or rel=='runs/ptq-evaluation-v1/truth.jsonl':
  raw=p.read_bytes();blobs[rel]=raw;members.append({'path':rel,'source':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':sha(raw)})
for name,p in [('RUNNING.md',D/'RUNNING.md'),('BOOK-LICENSE.txt',R/'LICENSE.md')]:
 raw=p.read_bytes();blobs[name]=raw;members.append({'path':name,'source':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':sha(raw)})
assert len([x for x in members if x['path'].endswith('.pt')])==5
manifest={'version':'reservation-translation-source-1','contains_training_targets_and_evaluation_truth':True,'contains_upstream_weights':False,
 'contains_optimizer_checkpoints':False,'runtime':'Python 3.13.7 / PyTorch 2.9.1+cpu / NumPy 2.3.5','full_training_executed':False,'native_low_bit_execution':False,'files':members}
blobs['package-manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
archive=A/'translation-source-v1.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for name,raw in sorted(blobs.items()):
  info=zipfile.ZipInfo(name,(2026,10,26,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,raw)
assert archive.stat().st_size<100_000_000
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and set(z.namelist())==set(blobs)
 for row in members:assert sha(z.read(row['path']))==row['sha256']
mapping=[]
def copy(p,name,role):
 q=A/name;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q);mapping.append({'source':p.relative_to(R).as_posix(),'asset':name,'sha256':sha(q.read_bytes()),'role':role})
for name in ['ptq-package-v1.zip','scorer-package-v2.zip']:copy(L/name,name,'unchanged independently verified original package')
copy(D/'RUNNING.md','RUNNING.md.txt','reader instructions')
copy(R/'LICENSE.md','BOOK-LICENSE.txt','original project license')
for p in sorted((L/'runs/ptq-evaluation-v2').glob('*.json')):copy(p,'results/'+p.name,'actual fixed-denominator diagnostic report; missing seeds preserved')
copy(R/'research/reservation-translation-ptq-v1/execution-summary.json','results/ptq-execution-summary.json','actual repeated-work counters, not independent examples')
assets=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())} for p in sorted(A.rglob('*')) if p.is_file()]
save(D/'assets.json',{'assets':assets,'source_mapping':mapping,'source_bundle_members':len(blobs),'source_bundle_original_file_hashes':members,'bundle_manifest':manifest})
print(json.dumps({'assets':len(assets),'source_bundle_members':len(blobs),'source_zip_bytes':archive.stat().st_size,'neural_calls':0,'old_Lab_changed':False}))
