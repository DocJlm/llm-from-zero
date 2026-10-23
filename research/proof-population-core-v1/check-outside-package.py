"""Execute this batch's core archive in a fresh retained directory outside the repo."""
from pathlib import Path,PurePosixPath
import hashlib,json,subprocess,sys,tempfile,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/144-proof-population'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
output=D/'outside-package-v1.json';assert not output.exists()
root=Path(tempfile.mkdtemp(prefix='llm-lab144-core-')).resolve();assert not root.is_relative_to(R.resolve())
write(D/'outside-package-location.json',{'retained_directory':str(root),'deleted':False})
archive=D/'lab144-core-v1.zip';package=json.loads((D/'package-check.json').read_text(encoding='utf8'));assert sha(archive)==package['sha256']
with zipfile.ZipFile(archive) as z:
 names=z.namelist();assert len(names)==len(set(names))==package['members'];assert sum(i.file_size for i in z.infolist())<50_000_000
 for info in z.infolist():
  p=PurePosixPath(info.filename);assert not p.is_absolute() and '..' not in p.parts and ':' not in info.filename and '\\' not in info.filename;assert info.external_attr>>16&0o170000!=0o120000
  dest=root.joinpath(*p.parts);assert dest.resolve().is_relative_to(root);dest.parent.mkdir(parents=True,exist_ok=True)
  with dest.open('xb') as f:f.write(z.read(info))
manifest=json.loads((root/'PACKAGE-MANIFEST.json').read_text(encoding='utf8'));assert set(names)=={f['path'] for f in manifest['files']}|{'PACKAGE-MANIFEST.json'}
for row in manifest['files']:assert sha(root/row['path'])==row['sha256'] and (root/row['path']).stat().st_size==row['bytes']
commands=[
 ('data',['build-data.py','--out','my-data']),
 ('data-check',['check-data.py','--data','my-data','--out','my-data-check']),
 ('core',['check-core.py','--data','my-data','--out','my-core-check','--scratch','my-scratch']),
 ('reference',['check-reference.py','--out','my-reference']),
 ('search',['search.py','--data','my-data','--split','test','--limit','4','--config','configs/search-small.json','--out','my-search']),
 ('evaluate',['evaluate.py','--data','my-data','--run','my-search','--out','my-evaluation']),
 ('full',['search.py','--data','my-data','--split','test','--limit','4','--config','configs/search-resume.json','--out','my-full']),
 ('paused',['search.py','--data','my-data','--split','test','--limit','4','--config','configs/search-resume.json','--stop-after-round','1','--out','my-paused']),
 ('resumed',['search.py','--data','my-data','--split','test','--limit','4','--config','configs/search-resume.json','--resume','my-paused/checkpoint.json','--out','my-resumed'])
]
statuses=[]
for label,args in commands:
 command=[sys.executable,'-B','-X','utf8',*args];start=time.perf_counter();p=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf8',timeout=120);seconds=time.perf_counter()-start
 (D/('outside-'+label+'.log')).write_text(p.stdout+p.stderr,encoding='utf8')
 row={'label':label,'command':command,'exit_code':p.returncode,'seconds':seconds};statuses.append(row);write(D/('outside-'+label+'.status.json'),row);assert p.returncode==0,(label,p.stderr)
matches=[]
for external,original in [('my-data','data-v2'),('my-data-check','data-check-v1'),('my-core-check','core-check-v2'),('my-reference','reference-v1'),('my-search','search-small-v1'),('my-evaluation','evaluation-v1'),('my-full','search-full-v1'),('my-paused','search-paused-v1'),('my-resumed','search-resumed-v1')]:
 files=sorted((L/original).glob('*'));assert {p.name for p in files}=={p.name for p in (root/external).glob('*')}
 for file in files:
  q=root/external/file.name;assert q.read_bytes()==file.read_bytes(),q
  matches.append({'external':q.relative_to(root).as_posix(),'original':file.relative_to(R).as_posix(),'sha256':sha(q)})
for file in ['checkpoint.json','results.json']:assert (root/'my-full'/file).read_bytes()==(root/'my-resumed'/file).read_bytes()
before={p.name:sha(p) for p in (root/'my-data').glob('*')}
command=[sys.executable,'-B','-X','utf8','build-data.py','--out','my-data'];p=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf8',timeout=120)
(D/'outside-overwrite.log').write_text(p.stdout+p.stderr,encoding='utf8');assert p.returncode!=0 and 'FileExistsError' in p.stderr
assert before=={p.name:sha(p) for p in (root/'my-data').glob('*')}
write(output,{'passed':True,'scope':'CPU rules only; no neural training/GPU/API generation','retained_directory':str(root),'archive_sha256':sha(archive),'members_verified':len(names),'commands':statuses,'commands_succeeded':len(statuses),'byte_identical_outputs':matches,'byte_identical_count':len(matches),'full_vs_resumed_identical':True,'overwrite_rejected':{'command':command,'exit_code':p.returncode,'existing_data_unchanged':True},'cleanup_performed':False})
print({'passed':True,'members':len(names),'commands':len(statuses),'byte_identical_outputs':len(matches),'overwrite_exit':p.returncode,'retained':str(root)})
