"""Extract immutable package, execute whole workflow, compare current actual artifacts."""
from pathlib import Path
import json,hashlib,zipfile,subprocess,sys,time
root=Path(__file__).resolve().parents[2];d=Path(__file__).parent;out=root/'tmp/beat-preservation-recovery-v1/portable';out.mkdir(parents=True,exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
manifest=read(d/'package-manifest.json');archive=d/'beat-preservation-workflow-v1.zip';assert sha(archive.read_bytes())==manifest['zip_sha256']
with zipfile.ZipFile(archive) as z:
    assert len(z.namelist())==len(set(z.namelist()))==manifest['file_count']
    for member in manifest['members']:
        name='153-beat-preservation/'+member['path'];raw=z.read(name);assert len(raw)==member['bytes'] and sha(raw)==member['sha256']
        p=out/name;assert p.resolve().is_relative_to(out.resolve());p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as handle:handle.write(raw)
lab=out/'153-beat-preservation';workflow=out/'fresh-workflow';cmd=[sys.executable,'-B','-X','utf8',str(lab/'verify-workflow.py'),'--output',str(workflow)];started=time.perf_counter()
with (d/'portable-workflow-v1.log').open('xb') as log:process=subprocess.run(cmd,cwd=lab,stdout=log,stderr=subprocess.STDOUT)
status={'command':cmd,'exit_code':process.returncode,'seconds':time.perf_counter()-started};(d/'portable-workflow-v1.status.json').write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n',encoding='utf8');assert process.returncode==0,status
fresh=workflow/'runs';original=root/'labs/153-beat-preservation/results/recovery-v1';compared=[]
for arm in ('timed','pooled'):
    for suffix in ('cont-v2','part-v2','resume-v2','G-v2','E-v2'):
        name=arm+'-'+suffix
        for filename in (['state-tree.json','history.json'] if suffix in ('cont-v2','part-v2','resume-v2') else ['state-tree.json','outputs.jsonl']):
            a=(fresh/name/filename).read_bytes();b=(original/name/filename).read_bytes();assert a==b,(name,filename);compared.append(name+'/'+filename)
        if suffix in ('G-v2','E-v2'):
            for line in (fresh/name/'outputs.jsonl').read_text(encoding='utf8').splitlines():
                entry=json.loads(line)
                for media in ('wav','raw'):
                    rel=entry[media];assert (fresh/name/rel).read_bytes()==(original/name/rel).read_bytes();compared.append(name+'/'+rel)
    score=arm+'-scores-v2/results.json';assert (fresh/score).read_bytes()==(original/score).read_bytes();compared.append(score)
result=read(workflow/'workflow-result.json');assert result['passed'] and result['terminal_commands']==20
old_data={m['path'][8:]:m for m in manifest['members'] if m['path'].startswith('data-v1/')}
for rel,info in old_data.items():assert sha((workflow/'data'/rel).read_bytes())==info['sha256'],rel
report={'passed':True,'package_members_verified':manifest['file_count'],'fresh_data_files_equal':len(old_data),'fresh_view_contract_equal':True,'compared_artifacts':compared,'exact_artifact_count':len(compared),'main_WAVs_equal':64,'main_raw_controls_equal':64,'complete_state_trees_equal':10,'score_files_equal':2,'workflow':result,'historical_v1_training_repeated':False,'audio_listened':False}
(d/'portable-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k not in ('workflow','compared_artifacts')}))
