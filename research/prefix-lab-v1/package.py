from pathlib import Path
import ast,hashlib,json,re,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/138-prefix-requests'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
model=json.loads((L/'model-check-v3/results.json').read_bytes());assert model['passed']
for p in L.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
root=sorted(p for p in L.iterdir() if p.is_file())
assert all(p.suffix in ['.py','.md','.txt'] for p in root)
paths=root[:]
for folder in ['arithmetic-v1','data-v1','data-check-v1','model-check-v3','design-budget-v1']:
 paths+=sorted(p for p in (L/folder).iterdir() if p.is_file())
assert not any(p.suffix in ['.pt','.pyc'] for p in paths)
for folder in ['data-v1','data-check-v1','model-check-v3']:
 provenance=json.loads((L/folder/'provenance.json').read_bytes())
 for name,value in provenance['sources'].items():assert sha(L/name)==value,(folder,name)
link_rows=[]
for p in [L/'README.md',L/'training-design.md',D/'model-candidate.md',D/'paper-candidate.md']:
 t=p.read_text(encoding='utf8');assert len(re.findall(r'^## ',t,re.M))==8
 if p.name!='training-design.md':assert t.count('<details>')==6
 for href in re.findall(r'\]\(([^)]+)\)',t):
  if re.match(r'https?://',href):continue
  target=(p.parent/href.split('#')[0]).resolve();assert target.exists(),(p,href)
  link_rows.append({'path':p.relative_to(R).as_posix(),'href':href})
manifest={'status':'portable_original_CPU_contract_lab_not_MiniMax_replication','format':1,'reference_model':'model-check-v3/results.json','reference_limits':'8worlds/32teacher requests;3seeds/2precision gradients;9five-stepFP64diagnostic paths with3stepreplay,not fulltraining or speed benchmark','excluded':['upstream sources/media','dependencies/environments/credentials','pretrained andrandom checkpoints','previous failed/checker versions'],'files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in paths]}
mp=L/'MANIFEST.json';assert not mp.exists();mp.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');paths.append(mp)
target=D/'lab138-prefix-requests-v1.zip';assert not target.exists()
with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in paths:
  info=zipfile.ZipInfo(p.relative_to(L).as_posix(),date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None and sorted(z.namelist())==sorted(p.relative_to(L).as_posix() for p in paths)
 for p in paths:assert z.read(p.relative_to(L).as_posix())==p.read_bytes()
record={'zip_path':target.relative_to(R).as_posix(),'bytes':target.stat().st_size,'sha256':sha(target),'members':len(paths),'files':manifest['files'],'local_links':link_rows,'sections_each':8,'answers_each_except_design':6,'no_upstream_dependencies_checkpoints':True}
(D/'package.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({k:record[k] for k in ['zip_path','bytes','sha256','members']}))
