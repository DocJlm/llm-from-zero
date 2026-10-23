from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
    p=D/name;assert not p.exists();p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
download=read(D/'browser-download-v1.json');p=R/download['saved_path'];original=R/'research/sparse-block-lab-v1/lab140-sparse-blocks-v2.zip'
assert p.read_bytes()==original.read_bytes() and p.stat().st_size==645414
with zipfile.ZipFile(p) as z:
    assert len(z.namelist())==31 and z.testzip() is None
    for n in z.namelist():assert z.read(n)==(R/'labs'/n).read_bytes()
old=read(R/'research/sparse-block-lab-v1/external-check.json');assert old['passed'] and old['package_sha256']==sha(p)
assert len(old['commands'])==6 and all(x['exit_code']==0 for x in old['commands'])
save('download-check.json',{'passed':True,'path':download['saved_path'],'bytes':p.stat().st_size,'sha256':sha(p),'members':31,'all_members_equal_final_original':True,'same_package_previously_verified_in_outside_Chinese_space_path':True,'previous_six_commands_all_exit0':True,'previous_record':'research/sparse-block-lab-v1/external-check.json','new_model_forwards':0})
viewed='''blocks-1365.png blocks-future-320.png probability-support-320.png probability-dark-320.png
v2-blocks-1365.png v2-blocks-future-320.png v2-probability-support-320.png v2-probability-dark-320.png
v3-blocks-controls-320.png v3-blocks-future-metrics-320.png v3-support-320.png v3-blocks-controls-1365.png
v4-blocks-controls-390.png v4-combine-320.png v4-dark-blocks-320.png v4-dark-support-320.png
model-top.png paper-middle.png paper-answers-390.png lab-answers-390.png v4-mean-320.png
lab-top.png lab-middle.png lab-table-320-right.png lab-formula-320.png model-font22-390.png search-section.png
search-v2-section.png v4-blocks-controls-1365.png v4-blocks-future-metrics-320.png paper-formula-2-320.png code-320.png reading-library.png'''.split()
assert len(viewed)==len(set(viewed))==33
invalid=set('blocks-1365.png blocks-future-320.png probability-support-320.png probability-dark-320.png v2-blocks-1365.png v2-blocks-future-320.png v2-probability-support-320.png v2-probability-dark-320.png search-section.png'.split())
rows=[]
for p in sorted((R/'output/playwright/minimax-m3-formal').glob('*.png')):
    seen=p.name in viewed
    note='Generated and retained; not visually inspected or credited.'
    if seen:
        if p.name in invalid:note='Inspected and rejected as final evidence: element capture offset (v1/v2) or stale search highlights (search v1).'
        elif 'formula' in p.name:note='Formula stays inside local horizontal scroll; focus outline and scroll bar visible. Keyboard motion independently checked.'
        elif 'code' in p.name:note='Bash commands stay inside local horizontal scroll. Clipboard and keyboard tests verify full content.'
        elif 'table' in p.name:note='Rightmost answer/evidence column is readable after local scroll, page width remains bounded.'
        elif 'font22' in p.name:note='22px paragraphs reflow at390px; no horizontal clipping.'
        elif 'search' in p.name:note='Fresh query has exact section text highlighted in first result; actual click lands on teacher-distribution.'
        elif 'reading-library' in p.name:note='M3 appears in reading history and favorites.'
        elif 'answers' in p.name:note='Expanded answers and related links remain readable at390px.'
        elif 'dark' in p.name:note='Dark mobile controls, labels, probabilities and selected states remain legible.'
        elif any(x in p.name for x in ['blocks','mean','support','combine']):note='Viewport capture shows wrapping labels, selected/future distinction and readable numeric results without element-crop offset.'
        else:note='Article heading, paragraph hierarchy and visible formula/design content are readable.'
    rows.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'actually_viewed':seen,'usable_visual_evidence':seen and p.name not in invalid,'observation':note})
assert len(rows)==98 and sum(x['actually_viewed'] for x in rows)==33
save('visual-review.json',{'generated':98,'actually_viewed':33,'not_credited_as_viewed':65,'viewed_rejected_as_final_evidence':9,'usable_viewed':24,'files':rows})
browser=read(D/'browser-final-v1.json');search=read(D/'browser-search-v2.json')
assert browser['passed'] and search['passed'] and not search['errors'] and not search['console']
assert [x['rank'] for x in search['queries']]==[1,1,1,1]
browser['search_ranks']=[x['rank'] for x in search['queries']];browser['search_anchor']=search['landing']
browser['basis']=['browser-final-v1.json','browser-search-v2.json'];browser['search_v1_rankings_superseded']=True
browser['corrections']=['Integration backlink marker assertion fixed against actual headings; failure retained.','v1/v2 long element captures had offset; v4 viewport captures replace them. v3 dark reload capture moved due to restore timing; kept failed log.','Search v1 could observe previous asynchronous results; v2 clears input and waits for zero options before each new query. Fresh ranks1/1/1/1 and exact anchor click verified.']
save('browser-acceptance.json',browser)
print(json.dumps({'passed':True,'download_bytes':645414,'download_members':31,'screenshots':98,'actually_viewed':33,'usable_viewed':24,'fresh_search_ranks':browser['search_ranks']}))
