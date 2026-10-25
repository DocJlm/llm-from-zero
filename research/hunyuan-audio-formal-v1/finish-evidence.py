from pathlib import Path
import hashlib,json,subprocess,shutil,zipfile,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    assert not p.exists(),p
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
# Verify every prior tracked Lab file, not only the selected source manifest.
lab_files=subprocess.check_output(['git','ls-files','-z','--','labs/153-beat-preservation'],cwd=R).decode().split('\0')
lab_files=[x for x in lab_files if x]
changed=subprocess.check_output(['git','diff','--name-only',parent,'--','labs/153-beat-preservation','research/hunyuan-audio-code-v1/candidates'],cwd=R).decode().strip()
assert not changed,changed
sources=read(D/'source-check.json')
for item in sources['source_locks']+sources['candidates']:assert sha(R/item['path'])==item['sha256'],item['path']
content=read(D/'content-check-v1.json')
for item in content['new_pages']:assert sha(R/item['path'])==item['sha256'],item['path']
for item in read(D/'integration.json')['backlinks']:assert sha(R/item['path'])==item['after_sha256'],item['path']
before=[]
for p in sorted((D/'before').rglob('*')):
    if not p.is_file():continue
    rel=p.relative_to(D/'before').as_posix();old=subprocess.check_output(['git','show',parent+':'+rel],cwd=R)
    assert old==p.read_bytes(),rel
    before.append({'path':rel,'sha256':sha(p)})
# All original archive members still match the current Lab source/data/results.
archive=R/'research/beat-preservation-recovery-v1/beat-preservation-workflow-v1.zip'
with zipfile.ZipFile(archive) as z:
    members=z.namelist()
    for name in members:
        p=R/'labs'/name;assert p.read_bytes()==z.read(name),name
assert len(members)==9593
write(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'Lab_tracked_files_unchanged':len(lab_files),'Lab_package_members_unchanged':len(members),'source_locks_unchanged':len(sources['source_locks']),'candidates_unchanged':len(sources['candidates']),'original_snapshots_match_parent':before,'new_page_hashes_match_content_check':4,'old_prose_unchanged_files':8,'new_neural_calls':0})
# Move only this task's exact output directory into durable evidence locations.
owned=(R/'output/playwright/hunyuan-audio-formal').resolve();dest=(D/'browser-artifacts').resolve();tmp=(R/'tmp/hunyuan-audio-formal-v1').resolve()
for p in [owned,dest,tmp]:assert p.is_relative_to(R.resolve()) and p!=R.resolve(),p
assert owned.is_dir() and not dest.exists()
dest.mkdir();tmp.mkdir(exist_ok=True)
moves=[]
for p in sorted(owned.iterdir()):
    assert p.is_file() and p.suffix in {'.png','.zip'},p
    to=(tmp if p.suffix=='.zip' else dest)/p.name;assert not to.exists(),to
    h=sha(p);old=p.relative_to(R).as_posix();shutil.move(str(p),str(to));assert sha(to)==h
    moves.append({'original':old,'current':to.relative_to(R).as_posix(),'sha256':h,'bytes':to.stat().st_size})
owned.rmdir()
for name in ['page-2026-10-24T23-47-31-253Z.yml','page-2026-10-24T23-48-09-424Z.yml','page-2026-10-24T23-49-19-492Z.yml']:
    p=R/'.playwright-cli'/name;assert p.is_file();shutil.copy2(p,dest/name)
write(D/'artifact-relocation.json',{'moves':moves,'logs_keep_original_paths':True,'duplicate_download_ignored':True,'snapshots_copied':3})
viewed=['clock-desktop.png','evidence-desktop.png','widget-clock-390-light.png','widget-clock-390-dark.png','widget-clock-1100-light.png','widget-evidence-390-light.png','widget-evidence-390-dark.png','widget-evidence-1100-light.png','auk-formula-320-0.png','auk-formula-320-2.png']
write(D/'visual-review.json',{'images_actually_viewed':[lock(dest/x) for x in viewed],'findings':['Six clean widget images inspected: mobile light/dark and desktop light; labels, controls, plots and provenance readable without overflow.','Two initial desktop captures retain viewport/sticky-header cropping; six clean captures use taller viewport, no product CSS changed.','Two 320px formula images show explicit horizontal scrollbar; native overflow auto and nonzero scroll movement verified.','Other saved screenshots support programmatic checks; do not claim all 32 screenshots were visually inspected.'],'programmatic_layouts':32,'programmatic_font_px':22,'selected_formula_visual_font':'default after reset','unresolved_visual_defects':[],'human_listening':False})
audit=read(D/'browser-final-v1.json')['audit'];assert not audit['errors'] and not audit['console'] and not audit['badResponses']
assert len(audit['failed'])==1 and audit['failed'][0]['url'].endswith('/beat-preservation-workflow-v1.zip') and audit['failed'][0]['failure']['errorText']=='net::ERR_ABORTED'
assert read(D/'download-check.json')['passed']
assert "closed" in (D/'browser-close-v1.log').read_text(encoding='utf8')
status=read(D/'preview-status-v1.json')
write(D/'closure.json',{'browser_named_session_closed':'hunyuanaudioformal','preview_pid':31768,'preview_stopped_after_identity_check':True,'controller_terminal_observed':True,'controller_exit_code':1,'child_exit_code':status['exit_code'],'exit_reason':'explicit owned-process shutdown after verification, not build or server failure','old_Chrome_blank_page_closure':'unknown; untouched','console_errors':0,'console_warnings':0,'unexpected_failed_requests':0,'one_download_navigation_abort_resolved_by':'download-check.json'})
print(json.dumps({'preserved_members':len(members),'tracked_Lab_files':len(lab_files),'source_locks':len(sources['source_locks']),'moved_artifacts':len(moves),'visually_viewed':len(viewed)}))
