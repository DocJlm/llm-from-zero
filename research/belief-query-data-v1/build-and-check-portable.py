from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,tempfile,time,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/159-belief-query'
sys.path.insert(0,str(L))
from common import read_rows,write_rows,write_json,file_info
shutil.copyfile(R/'LICENSE.md',L/'LICENSE.md')
portable=L/'portable';portable.mkdir(exist_ok=False)
files=[p for p in sorted(L.rglob('*'))if p.is_file()and 'portable'not in p.relative_to(L).parts]
members=[{'path':p.relative_to(L).as_posix(),**file_info(p)}for p in files]
manifest={'package':'belief-query-reference-v1','includes_private_environment_worlds':True,'neural_model_included':False,
          'files':members,'license':'LICENSE.md','upstream_snapshots_included':False}
target=portable/'belief-query-reference-v1.zip'
with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
    for p,row in zip(files,members):
        entry=zipfile.ZipInfo(row['path'],date_time=(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(entry,p.read_bytes())
    entry=zipfile.ZipInfo('PACKAGE_MANIFEST.json',date_time=(1980,1,1,0,0,0));entry.compress_type=zipfile.ZIP_DEFLATED
    z.writestr(entry,(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode())
external=Path(tempfile.mkdtemp(prefix='codex-belief-query-v1-')).resolve();assert not external.is_relative_to(R)
with zipfile.ZipFile(target)as z:
    for name in z.namelist():
        dest=(external/name).resolve();assert dest.is_relative_to(external)
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb')as f:f.write(z.read(name))
calls=[]
def run(label,args):
    start=time.perf_counter();log=D/(label+'.log');assert not log.exists()
    cmd=[sys.executable,'-B','-X','utf8',*args]
    with log.open('xb')as f:p=subprocess.run(cmd,cwd=external,stdout=f,stderr=subprocess.STDOUT)
    calls.append({'label':label,'args':args,'exit_code':p.returncode,'seconds':time.perf_counter()-start})
    assert p.returncode==0,label
run('package-hashes-v1',['verify_package.py'])
run('package-tests-v1',['test_belief.py'])
run('package-regenerate-v1',['generate_data.py','--seed','17','--out','rebuilt-data'])
expected_files=sorted((L/'data-v1').rglob('*'));rebuild_count=0
for old in expected_files:
    if old.is_file():assert old.read_bytes()==(external/'rebuilt-data'/old.relative_to(L/'data-v1')).read_bytes();rebuild_count+=1
inputs=[];worlds=[]
for split in ['train','validation','test','length_ood','combination_ood']:
    inputs+=read_rows(external/'data-v1/diagnostic'/split/'inputs.jsonl');worlds+=read_rows(external/'data-v1/diagnostic'/split/'worlds.jsonl')
write_rows(external/'external-inputs.jsonl',inputs);write_rows(external/'external-worlds.jsonl',worlds)
run('package-reference-v1',['belief_cli.py','reference','--inputs','external-inputs.jsonl','--worlds','external-worlds.jsonl','--out','outside-reference'])
baseline=L/'references-v1/diagnostic/minimax-q6'
actual=read_rows(external/'outside-reference/responses.jsonl.gz');assert actual==read_rows(baseline/'responses.jsonl.gz')
run('package-score-v1',['belief_cli.py','score','--inputs','external-inputs.jsonl','--worlds','external-worlds.jsonl','--responses','outside-reference/responses.jsonl.gz','--out','outside-score.json'])
assert json.loads((external/'outside-score.json').read_bytes())==json.loads((baseline/'score.json').read_bytes())
mapping={row['id']:f'OUTSIDE-{i:03d}'for i,row in enumerate(inputs)}
renamed_inputs=[{**x,'id':mapping[x['id']]}for x in inputs];renamed_worlds=[{**x,'id':mapping[x['id']]}for x in worlds]
write_rows(external/'renamed-inputs.jsonl',renamed_inputs);write_rows(external/'renamed-worlds.jsonl',renamed_worlds)
run('package-renamed-reference-v1',['belief_cli.py','reference','--inputs','renamed-inputs.jsonl','--worlds','renamed-worlds.jsonl','--out','renamed-reference'])
renamed=read_rows(external/'renamed-reference/responses.jsonl.gz')
assert renamed==[{**x,'id':mapping[x['id']]}for x in actual]
run('package-renamed-score-v1',['belief_cli.py','score','--inputs','renamed-inputs.jsonl','--worlds','renamed-worlds.jsonl','--responses','renamed-reference/responses.jsonl.gz','--out','renamed-score.json'])
base_score=json.loads((baseline/'score.json').read_bytes());base_score['rows']=[{**x,'id':mapping[x['id']]}for x in base_score['rows']]
assert base_score==json.loads((external/'renamed-score.json').read_bytes())
report={'passed':True,'archive':{'path':target.relative_to(R).as_posix(),**file_info(target)},'members':len(members)+1,
        'content_hashes_verified':len(members),'external_directory':str(external),'data_rebuilt_byte_identical_files':rebuild_count,
        'reference_rows_original_ids':80,'reference_rows_renamed_ids':80,'independent_scores_identical':True,
        'persistent_checkpoint_recovery_checked':False,'new_neural_calls':0,'calls':calls}
write_json(D/'portable-v1.json',report)
write_json(portable/'package-info.json',{k:v for k,v in report.items()if k not in ['external_directory','calls']})
print(json.dumps({k:v for k,v in report.items()if k!='calls'},ensure_ascii=False))
