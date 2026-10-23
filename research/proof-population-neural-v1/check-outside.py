"""Run the neural training chain outside the repository, using only the archive."""
from pathlib import Path,PurePosixPath
import hashlib,json,subprocess,sys,tempfile,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=R/'labs/144-proof-population/neural'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def write(p,obj):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
root=Path(tempfile.mkdtemp(prefix='llm-lab144-training-')).resolve();assert not root.is_relative_to(R.resolve());write(D/'outside-location.json',{'retained_directory':str(root),'deleted':False})
archive=D/'lab144-training-v1.zip';package=read(D/'package-check.json');assert sha(archive)==package['sha256']
with zipfile.ZipFile(archive) as z:
 names=z.namelist();assert len(names)==len(set(names))==package['members'];assert sum(i.file_size for i in z.infolist())<60_000_000
 for info in z.infolist():
  p=PurePosixPath(info.filename);assert not p.is_absolute() and '..' not in p.parts and ':' not in info.filename and '\\' not in info.filename;assert info.external_attr>>16&0o170000!=0o120000
  target=root.joinpath(*p.parts);assert target.resolve().is_relative_to(root);target.parent.mkdir(parents=True,exist_ok=True)
  with target.open('xb') as f:f.write(z.read(info))
manifest=read(root/'PACKAGE-MANIFEST.json');assert set(names)=={r['path'] for r in manifest['files']}|{'PACKAGE-MANIFEST.json'}
for row in manifest['files']:assert sha(root/row['path'])==row['sha256']
g='my-g3/checkpoint.pt';v='my-v3/checkpoint.pt'
commands=[
 ('g3',['neural/train.py','--data','data-v2','--stage','G','--updates','3','--global-batch','2','--dev-problems','2','--out','my-g3']),
 ('model',['neural/check-model.py','--data','data-v2','--checkpoint',g,'--out','my-model-check']),
 ('prepare-v',['neural/prepare.py','--data','data-v2','--stage','V','--source',g,'--limit','2','--dev-limit','1','--sample-tokens','8','--out','my-corpus-v']),
 ('v3',['neural/train.py','--data','data-v2','--stage','V','--source',g,'--corpus','my-corpus-v','--updates','3','--global-batch','2','--dev-problems','1','--out','my-v3']),
 ('prepare-f',['neural/prepare.py','--data','data-v2','--stage','F','--source',g,'--verifier',v,'--limit','2','--dev-limit','1','--sample-tokens','8','--out','my-corpus-f']),
 ('f3',['neural/train.py','--data','data-v2','--stage','F','--source',g,'--verifier',v,'--corpus','my-corpus-f','--updates','3','--global-batch','2','--dev-problems','1','--out','my-f3']),
 ('rl1',['neural/train.py','--data','data-v2','--stage','G-RL','--source',g,'--updates','1','--max-attempts','1','--global-batch','1','--sample-tokens','8','--dev-problems','1','--out','my-rl1']),
 ('sample',['neural/sample.py','--data','data-v2','--source',g,'--split','test','--limit','2','--max-tokens','64','--out','my-sample'])]
statuses=[]
for label,args in commands:
 command=[sys.executable,'-B','-X','utf8',*args];start=time.perf_counter();p=subprocess.run(command,cwd=root,capture_output=True,text=True,encoding='utf8',timeout=180);row={'label':label,'command':command,'exit_code':p.returncode,'seconds':time.perf_counter()-start};(D/('outside-'+label+'.log')).write_text(p.stdout+p.stderr,encoding='utf8');write(D/('outside-'+label+'.status.json'),row);statuses.append(row);assert p.returncode==0,(label,p.stderr)
matches=[]
for external,original in [('my-model-check','model-check-v2'),('my-corpus-v','corpus-v1'),('my-corpus-f','corpus-f1'),('my-sample','sample-v1')]:
 for p in sorted((N/original).glob('*')):
  q=root/external/p.name;assert q.read_bytes()==p.read_bytes(),q;matches.append({'external':q.relative_to(root).as_posix(),'original':p.relative_to(R).as_posix(),'sha256':sha(q)})
states=[]
for name in ['g3','v3','f3','rl1']:
 original=read(R/'tmp/proof144-neural-v2'/name/'training.json');actual=read(root/('my-'+name)/'training.json');original.pop('wall_seconds');actual.pop('wall_seconds');assert actual==original,name
 states.append({'stage':actual['stage'],'updates':actual['optimizer_updates'],'attempts':actual['rollout_or_training_attempts'],'payload_sha256':actual['checkpoint_payload_sha256'],'weights_sha256':actual['weights_sha256'],'optimizer_sha256':actual['optimizer_sha256'],'training_JSON_equal_except_wall_seconds':True})
write(D/'outside-check.json',{'passed':True,'retained_directory':str(root),'members_verified':len(names),'commands':statuses,'commands_succeeded':len(statuses),'byte_identical_outputs':matches,'byte_identical_count':len(matches),'training_states':states,'deleted':False,'scope':'Training-stage package; no neural search, GPU or full training completion claim'})
print({'passed':True,'commands':len(statuses),'byte_equal_outputs':len(matches),'training_states':len(states)})
