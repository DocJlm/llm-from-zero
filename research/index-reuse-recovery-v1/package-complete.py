from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for path in [L/'training-check-v1/results.json',L/'generation-check-v1/results.json',L/'isolation-v1/results.json',L/'scoring-controls-v1/results.json',L/'score-greedy-v1/scores.json',D/'greedy-recovery-v2.json']:assert json.loads(path.read_bytes())['passed']
source=json.loads((L/'runtime-source-v1.json').read_bytes())
for name,sha in source['source_sha256'].items():assert hashlib.sha256((L/name).read_bytes()).hexdigest()==sha
archive=D/'lab149-index-reuse-complete-v1.zip';members=[];excluded=[]
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(L.rglob('*')):
  if not p.is_file():continue
  if '.pt' in p.name:excluded.append(rec(p));continue
  assert p.suffix in ['.py','.md','.json','.jsonl','.log'] and not p.is_symlink(),p;name='149-index-reuse/'+p.relative_to(L).as_posix();i=zipfile.ZipInfo(name,(2026,10,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,p.read_bytes());members.append({'member':name,**rec(p)})
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==len(members)
 for row in members:assert hashlib.sha256(z.read(row['member'])).hexdigest()==row['sha256']
result={'passed':True,'archive':rec(archive),'members':members,'member_count':len(members),'tensor_files_excluded':excluded,'scope':'Complete implemented CPU workflow and full learning/GPU design; not full learning or GPU execution','no_upstream_snapshots_or_dependencies':True,'fixed_zip_timestamp_not_run_time':True}
with (D/'package-complete-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'members':len(members),'bytes':archive.stat().st_size,'tensors_excluded':len(excluded),'sha256':result['archive']['sha256']})
