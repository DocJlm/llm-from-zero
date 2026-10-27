"""Build a self-contained archive and actually run an isolated extracted copy."""
from pathlib import Path,PurePosixPath
import json,subprocess,sys,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/160-label-window'
sys.path.insert(0,str(L))
from common import SOURCE_FILES,OUTPUT_FILES,identity,read,canonical
assert read(D/'controls-check.json')['passed']
names=SOURCE_FILES+['reference-run/'+n for n in OUTPUT_FILES+['manifest.json']]
members={name:identity(L/name) for name in names}
metadata={'schema':'label-window-package-v1','files':members,'upstream_materials_bundled':False,'neural_training_implemented':False}
payload=(canonical(metadata)+'\n').encode('utf8')
archive=D/'package-v1/label-window-v1.zip';archive.parent.mkdir()
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name in names+['package-manifest.json']:
        info=zipfile.ZipInfo(name,(2026,10,27,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,payload if name=='package-manifest.json' else (L/name).read_bytes())
out=R/'tmp/label-window-cpu-v1/restored-v1';out.mkdir()
with zipfile.ZipFile(archive) as z:
    assert len(z.namelist())==23 and set(z.namelist())==set(names+['package-manifest.json'])
    for name in z.namelist():
        assert not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts and '\\' not in name
        p=out/name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(z.read(name))
        if name in members:assert identity(p)==members[name]
    assert z.testzip() is None
checks=[]
commands=[['verify_saved.py','reference-run'],['run.py','--out','outputs/fresh'],['verify_saved.py','outputs/fresh'],['-m','unittest','-v','test_contracts']]
for i,args in enumerate(commands):
    command=[sys.executable,'-B','-X','utf8',*args]
    p=subprocess.run(command,cwd=out,capture_output=True,text=True,encoding='utf8')
    log=D/f'package-command-{i+1}.log'
    with log.open('x',encoding='utf8') as f:f.write(p.stdout+p.stderr)
    assert p.returncode==0,(args,p.stdout,p.stderr)
    checks.append({'command':args,'exit_code':p.returncode,'log':log.relative_to(R).as_posix()})
same_outputs={n:identity(out/'outputs/fresh'/n)==identity(L/'reference-run'/n) for n in OUTPUT_FILES+['manifest.json']}
assert all(same_outputs.values())
result={'passed':True,'archive':{'path':archive.relative_to(R).as_posix(),**identity(archive)},'members':23,
    'member_manifest':members,'isolated_commands':checks,'fresh_run_matches_reference':same_outputs,
    'upstream_materials_bundled':False,'site_public_download_not_yet_integrated':True,'model_calls':0,'training_steps':0,'GPU_calls':0}
with (D/'package-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ['passed','archive','members','fresh_run_matches_reference']}))
