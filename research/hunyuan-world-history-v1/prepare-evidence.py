from pathlib import Path
import collections, hashlib, json, subprocess

R=Path(__file__).resolve().parents[2]; D=Path(__file__).parent
C=R/'.references/hunyuan-world-history-v1'
def read(p): return json.loads(p.read_text('utf8'))
def lock(p): return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def verify(row):
    assert lock(R/row['path'])=={k:row[k] for k in ['path','bytes','sha256']},row['path']
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')

parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs','package.json','package-lock.json',
                                   'research/hunyuan-world-primary-v1','research/hunyuan-world-geometry-v1'],cwd=R)
assert (D/'candidates/paper-hunyuan-world2.md').read_bytes()==(R/'research/hunyuan-world-geometry-v1/candidates/paper-hunyuan-world2.md').read_bytes()
for label in ['extract-v1','acquire-report-v1','render-world1-v1','render-mirror-v1','render-mirror-appendix-v1','render-play-v1','render-play-appendix-v1','arithmetic-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
checks=read(D/'candidate-check.json'); arithmetic=read(D/'arithmetic-results.json')
assert checks['passed'] and arithmetic['passed'] and arithmetic['groups']==18
assert [sum(x[k] for x in checks['candidates']) for k in ['sections','answers','formulas','local_links']]==[40,30,13,19]
oldlocks=read(R/'research/manifests/hunyuan-3d-formal-v1.json')['source_locks']
oldlocks+=read(R/'research/manifests/hunyuan-world-primary-v1.json')['files']
oldlocks+=read(R/'research/manifests/hunyuan-world-geometry-v1.json')['files']
for row in oldlocks:verify(row)
assert len(oldlocks)==158 and len({x['path'] for x in oldlocks})==158

notes={k:read(D/('notes-'+k+'.json')) for k in ['world1-v2','mirror-v1','play-v1']}
extractions={x['paper']:x for x in read(D/'paper-extraction.json')['papers']}
renders={}
for name in ['render-world1','render-mirror','render-mirror-appendix','render-play','render-play-appendix']:
    for row in read(D/(name+'.json')):
        key=(row['paper'],row['page']);assert key not in renders
        verify(row);renders[key]=row
text_rows=[];visual_rows=[]
for paper,note in notes.items():
    extraction=extractions[paper]
    assert note['full_text_read'] and note['text_pages_read']==list(range(1,extraction['pages']+1))
    assert len(note['page_notes'])==extraction['pages']
    for row in extraction['page_texts']:
        verify(row);i=row['page']
        observation=note['page_notes'][i-1];assert len(observation)>40
        text_rows.append({'paper':paper,'arxiv':note['arxiv'],'physical_page':i,
                          'text':{k:row[k] for k in ['path','bytes','sha256']},
                          'status':'text_actually_read','observation':observation})
    for i in note['visual_pages_read']:
        row=renders[(paper,i)]
        visual_rows.append({**row,'reading':'original_page_visually_inspected',
                            'physical_page':i,'observation':note['page_notes'][i-1]})
assert len(text_rows)==61 and len(visual_rows)==40 and len(renders)==40

support={x['path']:x for x in read(D/'support-reading.json')['files']}
files=[]
for row in read(D/'acquisition-v1.json')+[read(D/'acquisition-report-v1.json')]:
    verify(row);p=R/row['path'];stem=p.stem
    if row['git_blob']:
        raw=p.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
    if p.suffix=='.pdf' and stem in notes:
        n=notes[stem]
        status={'status':'full_report_text_read','physical_text_pages':n['text_pages_read'],
                'physical_visual_pages':n['visual_pages_read'],'notes':lock(D/('notes-'+stem+'.json'))}
    elif row['path'] in support:
        status=support[row['path']]
        count=len(p.read_text('utf8').splitlines())
        assert all(1<=a<=b<=count for a,b in status['ranges'])
        status={**status,'total_lines':count}
    elif p.suffix=='.html':
        status={'status':'identity_only','scope':'arXiv title/version/submission and revision history; not full HTML reading'}
    else:
        assert p.suffix=='.pdf'
        status={'status':'body_unread','text_extracted':stem in extractions,
                'reason':'later revision or distinct parallel technical report; no body reading credit'}
    files.append({**row,'acquisition_reading':row['reading'],'reading':status})
counts=dict(collections.Counter(x['reading']['status'] for x in files))
assert counts=={'full_report_text_read':3,'identity_only':5,'body_unread':3,'partial_text_read':3}
metadata=[]
for pin in read(D/'repository-pins.json'):
    repo=C/pin['repo'];head=read(repo/'head.json');tree=read(repo/'tree.json')
    assert head['sha']==pin['commit'] and not tree.get('truncated')
    blob=next(x['sha'] for x in tree['tree'] if x['path']=='README.md')
    acquired=next(x for x in files if x['path']==(repo/'README.md').relative_to(R).as_posix())
    assert acquired['git_blob']==blob
    metadata.extend([lock(repo/'head.json'),lock(repo/'tree.json')])

with (D/'page-reading.jsonl').open('x',encoding='utf8') as f:
    for row in text_rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
save(D/'visual-reading.json',visual_rows)
manifest={'version':'hunyuan-world-history-v1','parent_commit':parent,'files':files,
          'reading_counts':counts,'repository_pins':read(D/'repository-pins.json'),'repository_identity_locks':metadata,
          'paper_identity_record':lock(D/'paper-identities.json'),'page_ledger':lock(D/'page-reading.jsonl'),
          'visual_ledger':lock(D/'visual-reading.json'),'support_reading':lock(D/'support-reading.json'),
          'text_pages_read':61,'visual_pages_read':40,'new_report_full_readings':3,'new_Datawhale_credit':0,
          'previous_source_locks_verified':158,'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
          'execution_scope':{'original_arithmetic_groups':18,'source_model_forwards':0,'neural_forwards':0,
                             'autograd':0,'optimizer_updates':0,'pretrained_runs':0,'videos_or_online_demos':0},
          'not_claimed':['latest revision body read','all linked references read','new learning implementation',
                         'full model reproduced','world formal integration','whole-book completion']}
save(R/'research/manifests/hunyuan-world-history-v1.json',manifest)
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'old_source_locks_verified':158,
     'docs_labs_dependencies_unchanged':True,'old_candidate_bytes_unchanged':True,
     'copied_World2_candidate_identical':True,'report_text_pages':61,'original_visual_pages':40})
print(json.dumps({'passed':True,'sources':len(files),'reading_counts':counts,'metadata_locks':len(metadata),
                  'old_source_locks':158,'report_text_pages':61,'original_visual_pages':40}))
