from pathlib import Path
import hashlib,json,zipfile,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/151-preserve-edits';T=R/'tmp/preserve-edits-core-v1/package-check';U=T/'outside/151-preserve-edits'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def read(p):return json.loads(p.read_bytes())
assert read(D/'package-v1.status.json')['exit_code']==0 and read(D/'package-check.json')['passed']
assert read(D/'protocol-v2.status.json')['exit_code']==0
prior={x['path']:x for x in read(D/'package-check.json')['archive_files']};current={p.relative_to(L).as_posix():rec(p) for p in sorted(L.rglob('*')) if p.is_file()}
changed={name for name in prior if current[name]['sha256']!=prior[name]['sha256']};added=set(current)-set(prior)
assert changed=={'README.md','training-design.md','protocol.py','check-protocol.py'},changed
assert added=={'results/protocol-v2/result.json'},added
assert set(prior)<=set(current)
for name in prior:assert sha(U/name)==prior[name]['sha256'],name
archive=T/'151-preserve-edits-core-final.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name in current:z.write(L/name,'151-preserve-edits/'+name)
with zipfile.ZipFile(archive) as z:
    assert len(z.infolist())==len(current)
    for name,row in current.items():
        raw=z.read('151-preserve-edits/'+name);assert hashlib.sha256(raw).hexdigest()==row['sha256'] and raw==(L/name).read_bytes()
        if name in changed|added:
            dest=(U/name).resolve();assert U.resolve() in dest.parents;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
for name,row in current.items():assert sha(U/name)==row['sha256'],name
cmd=[sys.executable,'-B','-X','utf8','check-protocol.py','--data','data-rebuilt','--out','external-protocol-v2'];log=T/'protocol-v2.log'
with log.open('xb') as f:p=subprocess.run(cmd,cwd=U,stdout=f,stderr=subprocess.STDOUT)
assert p.returncode==0 and read(U/'external-protocol-v2/result.json')==read(L/'results/protocol-v2/result.json')
commands_dir=D/'package-commands';commands_dir.mkdir();results_dir=D/'package-results';results_dir.mkdir()
for p in sorted(T.glob('command-*.log'))+[T/'overwrite-rejection.log',log]:(commands_dir/p.name).write_bytes(p.read_bytes())
for name in ['external-data-check','external-protocol','external-model','external-score','external-estimates','external-protocol-v2']:(results_dir/(name+'.json')).write_bytes((U/name/'result.json').read_bytes())
result={'passed':True,'archive':rec(archive),'final_members':len(current),'final_member_bytes':sum(x['bytes'] for x in current.values()),'changed_members':sorted(changed),'added_members':sorted(added),'initial_full_rebuild_record':rec(D/'package-check.json'),'final_files':list(current.values()),'final_member_hashes_checked':True,'outside_tree_matches_final_members':True,'targeted_protocol_check':{'exit_code':0,'result':rec(results_dir/'external-protocol-v2.json'),'checks':22},'core_math_data_and_scoring_sources_unchanged':True,'new_neural_calls_in_delta_check':0,'scope':'Initial bundle: full data rebuild, six successful commands, one expected overwrite refusal. Final bundle: four code/doc changes plus one result only; all ZIP/tree member hashes checked, updated protocol rerun. Unchanged model/data/scorer tests reused with source identity.'}
with (D/'package-final-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:result[k] for k in ['passed','final_members','final_member_bytes','changed_members','added_members']},ensure_ascii=False))
