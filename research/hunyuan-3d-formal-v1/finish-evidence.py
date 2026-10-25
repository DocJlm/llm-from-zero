from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','labs/154-star-surface','research/hunyuan-3d25-adoption-v1/candidates','package.json','package-lock.json'],cwd=R)
old={}
for name,key in [('hunyuan-3d-lab-core-v1','files'),('hunyuan-3d-lab-assets-v1','new_or_changed_lab_files'),('hunyuan-3d-lab-run-v1','new_or_changed_lab_files')]:
    for row in read(R/'research/manifests'/(name+'.json'))[key]:old[row['path']]=row
tracked={x for x in subprocess.check_output(['git','ls-files','-z','--','labs/154-star-surface'],cwd=R).decode('utf8').split('\0') if x}
assert tracked==set(old),(len(tracked),len(old))
for rel,row in old.items():assert sha(R/rel)==row['sha256'],rel
sources=read(D/'source-check.json')
for row in sources['source_locks']+sources['candidates']:assert sha(R/row['path'])==row['sha256'],row['path']
for row in read(D/'content-check-v2.json')['new_pages']:assert sha(R/row['path'])==row['sha256'],row['path']
for row in read(D/'integration.json')['backlinks']:assert sha(R/row['path'])==row['after_sha256'],row['path']
before=[p for p in sorted((D/'before').rglob('*')) if p.is_file()]
payload=''.join(parent+':'+p.relative_to(D/'before').as_posix()+'\n' for p in before).encode('utf8')
raw=subprocess.check_output(['git','cat-file','--batch'],cwd=R,input=payload);offset=0
for p in before:
    end=raw.index(b'\n',offset);head=raw[offset:end].split();assert head[1]==b'blob';size=int(head[2]);start=end+1;assert raw[start:start+size]==p.read_bytes(),p
    offset=start+size+1
assert offset==len(raw)
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'Lab_tracked_files_unchanged':len(old),'frozen_sources':len(sources['source_locks']),
    'candidates_unchanged':5,'old_reader_prose_unchanged':6,'snapshots_match_parent':len(before),'project_dependencies_unchanged':True,
    'package_original_files_preserved':read(D/'package-check.json')['all_original_package_files_unchanged']})
# Only relocate this batch's exact artifact directory, with checked absolute targets.
owned=(R/'output/playwright/hunyuan-3d-formal').resolve();dest=(D/'browser-artifacts').resolve();tmp=(R/'tmp/hunyuan-3d-formal-v1').resolve()
for p in [owned,dest,tmp]:assert p.is_relative_to(R.resolve()) and p!=R.resolve()
assert owned.is_dir() and not dest.exists();dest.mkdir();tmp.mkdir(exist_ok=True);moves=[]
for p in sorted(owned.iterdir()):
    assert p.is_file() and p.suffix in ['.png','.zip'];target=(tmp if p.suffix=='.zip' else dest)/p.name;assert not target.exists()
    original=p.relative_to(R).as_posix();h=sha(p);shutil.move(str(p),str(target));assert sha(target)==h
    moves.append({'original':original,'current':target.relative_to(R).as_posix(),'sha256':h,'bytes':target.stat().st_size})
owned.rmdir();save(D/'artifact-relocation.json',{'moves':moves,'logs_retain_original_paths':True,'duplicate_download_kept_in_ignored_tmp':True})
assert read(D/'browser-final-v1.json')['passed'];assert read(D/'download-check.json')['passed']
assert 'closed' in (D/'browser-close-v1.log').read_text('utf8')
status=read(D/'preview-status-v1.json');identity=read(D/'preview-stop-identity.json')
assert identity['verified_owner'] and identity['port']==4214
save(D/'closure.json',{'browser_session_closed':'hunyuan3dformal','preview_pid':identity['pid'],'preview_identity_verified':True,'port':4214,
    'controller_terminal_observed':True,'child_exit_code':status['exit_code'],'reason':'explicit owned-preview shutdown after verification, not build/server failure',
    'outside_package_directory_retained':read(D/'package-owner.json')['directory'],'outside_persistent_processes':False,'other_browsers_or_services_untouched':True})
print(json.dumps({'passed':True,'Lab_files_preserved':len(old),'source_locks':len(sources['source_locks']),'moved_artifacts':len(moves)}))
