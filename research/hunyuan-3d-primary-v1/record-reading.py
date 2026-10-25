from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-3d-primary-v1'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists(),p
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
notes=[read(D/'notes-3d1.json'),read(D/'notes-3d2-part1.json'),read(D/'notes-3d2-part2.json'),read(D/'notes-3d21.json'),read(D/'notes-3d25.json')]
ex={p['paper']:p for p in read(D/'paper-extraction.json')['papers']};pages=[];visual=[];supports=[]
for note in notes:
    name=note['paper'];nums=note['text_pages_read'];assert len(nums)==len(note['page_notes'])
    for n,observation in zip(nums,note['page_notes']):
        p=C/'papers'/(name+'-pages')/f'{n:03d}.txt';assert lock(p)['sha256']==ex[name]['page_texts'][n-1]['sha256']
        pages.append({'paper':name,'page':n,'status':'full_page_text_read','observation':observation,'text':lock(p),'PDF':ex[name]['pdf'],'execution':'no_model_or_GPU'})
    nums=note.get('visual_pages_read',note.get('visual_pages_read_so_far',note.get('additional_visual_pages_read',[])))
    for n in nums:visual.append({'paper':name,'page':n,'status':'original_page_pixels_viewed','image':lock(C/'papers/rendered'/name/f'{n:03d}.png'),'observations_in':f'notes-{name.split("-")[0]}'+('.json' if name!='3d2-v5' else '-part1/part2.json')})
    for name in note.get('support_full_text_read',[]):supports.append({'status':'full_text_read','source':lock(C/name),'scope':'entire README prose, code and tables; referenced images/video/linked source not implicitly read','observations':note['support_observations']})
assert len(pages)==67 and len(visual)==34 and len(supports)==3
assert len({(r['paper'],r['page']) for r in pages})==67
ledger=R/'research/reading/hunyuan-3d-pages-v1.jsonl';assert not ledger.exists();ledger.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in pages),encoding='utf8')
save(D/'visual-reading.json',visual);save(D/'support-reading.json',supports)
acquisition=read(D/'acquisition-v1.json');files=[]
fullsupport={r['source']['path'] for r in supports}
for row in acquisition:
    p=R/row['path'];assert lock(p)['sha256']==row['sha256']
    scope='downloaded_not_read'
    if row['path'] in fullsupport:scope='full_text_read'
    elif p.suffix=='.pdf':scope='full_text_read; selected_page_visual_scope_in_ledger'
    elif p.name.endswith('-abstract.html'):scope='version_identity_and_abstract_checked_via_web; not_full_HTML_read'
    files.append({**row,'reading':scope})
pins=read(D/'repository-pins.json')
for pin in pins:
    for name in ['head.json','tree.json']:files.append({**lock(C/pin['repo']/name),'reading':'metadata_identity_and_selected_root_file_inventory_only'})
save(R/'research/manifests/hunyuan-3d-primary-v1.json',{'version':'hunyuan-3d-primary-v1','parent_commit':read(D/'start.json')['parent_commit'],'repositories':pins,'files':files,'papers':list(ex.values()),'visual_pages':visual,'support_full_text_files':supports,'new_paper_text_pages':67,'new_visual_page_count':34,'Datawhale_prior_mapping':'hunyuan-3d-primary-v1/prior-reading-mapping.json','new_Datawhale_credit':0,'new_code_full_read_credit':0,'world2_full_paper_read':False})
print(json.dumps({'paper_pages':67,'visual_pages':34,'README_full':3,'identity_files':len(files),'new_Datawhale_credit':0}))
