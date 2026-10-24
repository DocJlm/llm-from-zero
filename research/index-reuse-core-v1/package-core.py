from pathlib import Path
import zipfile,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/149-index-reuse'
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
for p in ['data-check-v3/results.json','protocol-v1/results.json','model-v2/results.json','targets-v1/results.json','estimates-v1/estimates.json']:assert json.loads((L/p).read_bytes())['passed']
contract=json.loads((L/'source-contracts.json').read_bytes())
for name,sha in contract['source_sha256'].items():assert hashlib.sha256((L/name).read_bytes()).hexdigest()==sha
members=[];archive=D/'lab149-index-reuse-core-v1.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(L.rglob('*')):
  if not p.is_file():continue
  assert p.suffix in ['.py','.md','.json','.jsonl'] and not p.is_symlink(),p
  name='149-index-reuse/'+p.relative_to(L).as_posix();info=zipfile.ZipInfo(name,(2026,10,24,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes());members.append({'member':name,**rec(p)})
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and len(z.namelist())==len(members)
 for row in members:assert hashlib.sha256(z.read(row['member'])).hexdigest()==row['sha256']
result={'passed':True,'archive':rec(archive),'member_count':len(members),'members':members,'scope':'Core only; no full training/generation/scoring runtime','fixed_zip_timestamp':'2026-10-24 00:00 for deterministic packaging, not run timestamp','no_dependencies_upstream_snapshots_or_tensors':True}
with (D/'package-core-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'members':len(members),'bytes':archive.stat().st_size,'sha256':result['archive']['sha256']})
