from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=(R/'output/playwright/hunyuan-large-formal').resolve();T=(R/'tmp/hunyuan-large-formal-download').resolve()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert O.is_relative_to(R.resolve()) and T.is_relative_to(R.resolve());visual=json.loads((D/'visual-review.json').read_bytes());expected={Path(x['original_capture_path']).name for x in visual['files']}|{'expert-cache-download-v1.zip'};assert {p.name for p in O.iterdir()}==expected
for row in visual['files']:
 original=(R/row['original_capture_path']).resolve();archive=(R/row['path']).resolve();assert original.parent==O and archive.is_relative_to(D.resolve()) and sha(original)==sha(archive)==row['sha256'];original.unlink()
original=O/'expert-cache-download-v1.zip';T.mkdir(parents=True,exist_ok=True);dest=T/original.name;assert dest.parent==T and not dest.exists();value=json.loads((D/'download-check.json').read_bytes());assert sha(original)==value['sha256'];original.replace(dest);assert sha(dest)==value['sha256'];value['original_capture_path']=value['path'];value['path']=dest.relative_to(R).as_posix();value['committed_reference']='research/expert-cache-lab-v1/lab145-expert-cache-v1.zip';write(D/'download-check.json',value);assert not list(O.iterdir())
write(D/'archive-completion.json',{'passed':True,'screenshots_archived_identical':31,'only_verified_duplicate_originals_removed':True,'download_moved_to':dest.relative_to(R).as_posix(),'source_and_destination_resolved_inside_workspace':True,'recursive_delete_or_move':False,'old_or_unrelated_directories_touched':False})
write(D/'finalization-recovery.json',{'first_finalize_exit':1,'reason':'Assumed raw preview subprocess code1; observed raw Windows termination code4294967295 while outer command exit1','raw_status_preserved':True,'PID_command_checked_before_stop':True,'listener_after_stop':0,'first_finalize_wrote_maintenance':False,'repair':'Check actual recorded raw code separately from outer command and document both'})
print('31 image archives verified; redundant originals removed; exact download preserved in owned tmp')
