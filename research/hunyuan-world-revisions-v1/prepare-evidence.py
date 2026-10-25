from pathlib import Path
import collections,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(row):assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']},row['path']
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json',
    'research/hunyuan-world-primary-v1','research/hunyuan-world-geometry-v1','research/hunyuan-world-history-v1'],cwd=R)
for name in ['paper-hunyuan-world1.md','paper-hunyuan-world2.md']:
    assert (D/'candidates'/name).read_bytes()==(R/'research/hunyuan-world-history-v1/candidates'/name).read_bytes()
for label in ['extract-v2','identity-v1','render-mirror-v1','render-play-v1','render-tech-v1','arithmetic-v2']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
assert read(D/'arithmetic-v1.status.json')['exit_code']==1
checks=read(D/'candidate-check.json');assert checks['passed']
assert [sum(x[k] for x in checks['candidates']) for k in ['sections','answers','formulas','local_links']]==[40,30,13,19]
assert read(D/'adoption-check.json')['passed'] and read(D/'adoption-check.json')['groups']==12
oldlocks=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
for name in ['hunyuan-world-primary-v1','hunyuan-world-geometry-v1','hunyuan-world-history-v1']:
    oldlocks+=read(R/'research/manifests'/f'{name}.json')['files']
assert len(oldlocks)==172 and len({x['path'] for x in oldlocks})==172
for row in oldlocks:verify(row)

notes={name:read(D/f'notes-{name}.json') for name in ['mirror-v2','play-v2','world15-tech']}
extract={x['paper']:x for x in read(R/'research/hunyuan-world-history-v1/paper-extraction.json')['papers']}
extract['world15-tech']=read(D/'technical-report-extraction.json')
renders={}
for name in ['mirror','play','tech']:
    for row in read(D/f'render-{name}.json'):
        verify(row);key=(row['paper'],row['page']);assert key not in renders;renders[key]=row
texts=[];images=[];sources=[]
for source in read(D/'reused-source-locks.json'):
    verify(source);paper=Path(source['path']).stem;note=notes[paper];total=extract[paper]['pages']
    assert len(note['page_notes'])==len(note['text_pages_read'])
    assert all(1<=i<=total for i in note['text_pages_read'])
    assert sorted(note['text_pages_read']+note['unread_text_pages'])==list(range(1,total+1))
    if note['status']=='full_report_text_read':assert note['text_pages_read']==list(range(1,total+1))
    pages={x['page']:x for x in extract[paper]['page_texts']}
    for i in note['text_pages_read']:
        row=pages[i];verify(row);observation=note['page_notes'][str(i)];assert observation.strip()
        texts.append({'paper':paper,'physical_page':i,'text':{k:row[k] for k in ['path','bytes','sha256']},
                      'reading':'text_actually_read','observation':observation})
    for i in note['visual_pages_read']:
        row=renders[(paper,i)]
        images.append({**row,'reading':'original_page_visually_inspected','observation':note['page_notes'][str(i)]})
    sources.append({**source,'reused_from':'hunyuan-world-history-v1',
                    'reading':{k:note[k] for k in ['status','text_pages_read','visual_pages_read','unread_text_pages']},
                    'notes':lock(D/f'notes-{paper}.json')})
assert len(texts)==47 and len(images)==len(renders)==35
identity=read(D/'identity-check.json');verify(identity['source']);verify(identity['report_metadata'])
assert b'2025-12-14T15:04:41Z' in (R/identity['report_metadata']['path']).read_bytes()
sources.append({**identity['source'],'reading':{'status':'identity_and_abstract_only','full_paper_read':False}})
with (D/'page-reading.jsonl').open('x',encoding='utf8') as f:
    for row in texts:f.write(json.dumps(row,ensure_ascii=False)+'\n')
save(D/'visual-reading.json',images)
manifest={'version':'hunyuan-world-revisions-v1','parent_commit':parent,'files':sources,
          'reading_counts':dict(collections.Counter(x['reading']['status'] for x in sources)),
          'new_downloaded_sources':1,'reused_PDF_sources':3,'new_report_full_readings':1,'revised_reports_partial_read':2,
          'text_pages_read':47,'visual_pages_read':35,'new_Datawhale_credit':0,
          'old_source_locks_verified':172,'unique_cumulative_sources_after_batch':173,
          'paper_identity':lock(D/'identity-check.json'),'report_metadata':identity['report_metadata'],
          'page_ledger':lock(D/'page-reading.jsonl'),'visual_ledger':lock(D/'visual-reading.json'),
          'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
          'execution_scope':{'arithmetic_groups':12,'neural_forwards':0,'autograd':0,'optimizer_updates':0,
                             'pretrained_runs':0,'upstream_code_execution':0,'videos_or_demos':0},
          'known_failures_preserved':lock(D/'failure-resolution.json'),
          'adoption_scope':'Selected later-revision concepts and independent system-report scope; no full revised-paper or WorldCompass-paper reading claim'}
save(R/'research/manifests/hunyuan-world-revisions-v1.json',manifest)
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'old_source_locks_verified':172,
     'docs_labs_dependencies_old_candidates_unchanged':True,'World1_World2_copies_identical':True,
     'text_pages_read':47,'visual_pages_read':35,'technical_report_full':True,'revision_reports_partial':2})
print(json.dumps({'passed':True,'text_pages_read':47,'visual_pages_read':35,'full_reports':1,'partial_reports':2,'old_source_locks':172}))
