"""Recreate five small checkpoints and run online search outside the checkout."""
from pathlib import Path,PurePosixPath
import hashlib,json,subprocess,sys,tempfile,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=R/'labs/144-proof-population/neural'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,value):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
root=Path(tempfile.mkdtemp(prefix='llm-lab144-online-')).resolve();assert not root.is_relative_to(R.resolve());write(D/'outside-location.json',{'retained_directory':str(root),'deleted':False})
archive=D/'lab144-online-v1.zip';package=read(D/'package-check.json');assert sha(archive)==package['sha256']
with zipfile.ZipFile(archive) as z:
 names=z.namelist();assert len(names)==len(set(names))==package['members'];assert sum(i.file_size for i in z.infolist())<80_000_000
 for info in z.infolist():
  p=PurePosixPath(info.filename);assert not p.is_absolute() and '..' not in p.parts and ':' not in info.filename and '\\' not in info.filename and info.external_attr>>16&0o170000!=0o120000
  target=root.joinpath(*p.parts);assert target.resolve().is_relative_to(root);target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb') as f:f.write(z.read(info))
manifest=read(root/'PACKAGE-MANIFEST.json');assert set(names)=={r['path'] for r in manifest['files']}|{'PACKAGE-MANIFEST.json'}
for row in manifest['files']:assert sha(root/row['path'])==row['sha256']
g='my-g3/checkpoint.pt';v='my-v3/checkpoint.pt';f='my-f3/checkpoint.pt';patch='my-patch3/checkpoint.pt';rank='my-rank3/checkpoint.pt'
search=['neural/search-online.py','--data','data-v2','--config','neural/configs/online-small.json','--split','test','--limit','2','--g',g,'--v',v,'--f',f,'--patch',patch,'--rank',rank]
commands=[
 ('g3',['neural/train.py','--data','data-v2','--stage','G','--updates','3','--global-batch','2','--dev-problems','2','--out','my-g3']),
 ('v3',['neural/train.py','--data','data-v2','--stage','V','--source',g,'--corpus','neural/corpus-v1','--updates','3','--global-batch','2','--dev-problems','1','--out','my-v3']),
 ('f3',['neural/train.py','--data','data-v2','--stage','F','--source',g,'--verifier',v,'--corpus','neural/corpus-f1','--updates','3','--global-batch','2','--dev-problems','1','--out','my-f3']),
 ('patch3',['neural/train-online-roles.py','--data','data-v2','--stage','PATCH','--source',f,'--corpus','neural/online-role-data-v2','--updates','3','--global-batch','2','--out','my-patch3']),
 ('rank3',['neural/train-online-roles.py','--data','data-v2','--stage','RANK','--source',v,'--corpus','neural/online-role-data-v2','--updates','3','--global-batch','2','--out','my-rank3']),
 ('full',search+['--out','my-full']),
 ('paused',search+['--stop-after-round','1','--out','my-paused']),
 ('resumed',search+['--resume','my-paused/checkpoint.json','--out','my-resumed']),
 ('evaluation',['neural/evaluate-online.py','--data','data-v2','--run','my-full','--out','my-evaluation']),
 ('replay',['neural/search-online.py','--data','data-v2','--config','neural/configs/online-small.json','--split','test','--limit','2','--replay','my-full/checkpoint.json','--out','my-replay'])]
statuses=[]
for label,args in commands:
 command=[sys.executable,'-B','-X','utf8',*args];start=time.perf_counter();p=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf8',timeout=180);row={'label':label,'command':command,'exit_code':p.returncode,'seconds':time.perf_counter()-start};(D/('outside-'+label+'.log')).write_text(p.stdout+p.stderr,encoding='utf8');write(D/('outside-'+label+'.status.json'),row);statuses.append(row);assert p.returncode==0,(label,p.stderr)
matches=[]
for name,original in [('full','online-full-v2'),('paused','online-paused-v2'),('resumed','online-resumed-v2'),('evaluation','online-evaluation-v2'),('replay','online-replay-v2')]:
 for path in sorted((N/original).glob('*.json')):
  external=root/('my-'+name)/path.name;assert external.read_bytes()==path.read_bytes(),external;matches.append({'external':external.relative_to(root).as_posix(),'original':path.relative_to(R).as_posix(),'sha256':sha(external)})
training=[]
for name in ['g3','v3','f3','patch3','rank3']:
 prior=R/('tmp/proof144-neural-v2' if name in ['g3','v3','f3'] else 'tmp/proof144-online-v2')/name
 actual=read(root/('my-'+name)/'training.json');expected=read(prior/'training.json');actual.pop('wall_seconds',None);expected.pop('wall_seconds',None);assert actual==expected,name
 assert sha(root/('my-'+name)/'checkpoint.pt')==sha(prior/'checkpoint.pt'),name
 training.append({'stage':actual['stage'],'updates':actual['optimizer_updates'],'checkpoint_file_sha256':sha(prior/'checkpoint.pt'),'payload_sha256':actual['checkpoint_payload_sha256'],'training_equal_except_wall_seconds':True})
assert (root/'my-full/checkpoint.json').read_bytes()==(root/'my-resumed/checkpoint.json').read_bytes()==(root/'my-replay/checkpoint.json').read_bytes()
write(D/'outside-check.json',{'passed':True,'retained_directory':str(root),'members_verified':len(names),'archive_sha256':sha(archive),'commands':statuses,'commands_succeeded':len(statuses),'byte_identical_outputs':matches,'byte_identical_count':len(matches),'recreated_training_states':training,'no_repository_weights_or_reference_snapshots_used':True,'deleted':False,'scope':'Bounded CPU standalone execution; not complete training or GPU validation'})
print({'passed':True,'commands':len(statuses),'byte_equal_outputs':len(matches),'recreated_models':len(training)})
