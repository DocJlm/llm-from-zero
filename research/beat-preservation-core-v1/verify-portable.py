"""Extract, verify every member, rebuild all data and execute a bounded probe."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,time,shutil
root=Path(__file__).resolve().parents[2];evidence=Path(__file__).parent;out=root/'tmp/beat-preservation-core-v1/portable'
out.mkdir(parents=True,exist_ok=False)
manifest=json.loads((evidence/'package-manifest.json').read_text(encoding='utf8'));zip_path=evidence/'beat-preservation-core-v1.zip'
assert hashlib.sha256(zip_path.read_bytes()).hexdigest()==manifest['zip_sha256']
with zipfile.ZipFile(zip_path) as z:
    assert len(z.namelist())==len(set(z.namelist()))==manifest['file_count']
    for m in manifest['members']:
        name='153-beat-preservation/'+m['path'];dest=out/name;assert dest.resolve().is_relative_to(out.resolve())
        raw=z.read(name);assert len(raw)==m['bytes'] and hashlib.sha256(raw).hexdigest()==m['sha256']
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(raw)
lab=out/'153-beat-preservation';rebuilt=out/'rebuilt-data';commands=[]
def run(label,argv,expected=0):
    started=time.time()
    with (evidence/(label+'.log')).open('xb') as f:proc=subprocess.run(argv,cwd=lab,stdout=f,stderr=subprocess.STDOUT)
    status={'command':[str(x) for x in argv],'cwd':str(lab),'exit_code':proc.returncode,'expected_exit_code':expected,'seconds':time.time()-started}
    (evidence/(label+'.status.json')).write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf8');commands.append(status)
    assert proc.returncode==expected,(label,proc.returncode)
    print(label+' terminal '+str(proc.returncode),flush=True)
run('portable-rebuild-v1',[sys.executable,'-B','-X','utf8',str(lab/'build-data.py'),'--output',str(rebuilt)])
data_members=[m for m in manifest['members'] if m['path'].startswith('data-v1/')]
assert {p.relative_to(rebuilt).as_posix() for p in rebuilt.rglob('*') if p.is_file()}=={m['path'][8:] for m in data_members}
for m in data_members:
    raw=(rebuilt/m['path'][8:]).read_bytes();assert len(raw)==m['bytes'] and hashlib.sha256(raw).hexdigest()==m['sha256'],m['path']
run('portable-probe-v1',[sys.executable,'-B','-X','utf8',str(evidence/'portable-probe.py'),'--lab',str(lab),'--data',str(rebuilt),'--output',str(out/'probe')])
run('portable-overwrite-refusal-v1',[sys.executable,'-B','-X','utf8',str(lab/'build-data.py'),'--output',str(rebuilt)],expected=1)
# The refusal must leave every rebuilt byte unchanged.
for m in data_members:assert hashlib.sha256((rebuilt/m['path'][8:]).read_bytes()).hexdigest()==m['sha256']
probe=json.loads((out/'probe/results.json').read_text(encoding='utf8'))
report={'passed':True,'package_members_verified':manifest['file_count'],'data_rebuilt_same_bytes':len(data_members),'overwrite_refused_without_changes':True,'probe':probe,'commands':commands,'runtime':'existing CPU environment; no install or external model'}
(evidence/'portable-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ('commands','probe')}))
