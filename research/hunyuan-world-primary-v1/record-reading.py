from pathlib import Path
import hashlib,json,collections
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-world-primary-v1'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
notes=[(p,read(p)) for p in sorted(D.glob('reading-notes-*.json'))]
ex=read(D/'paper-extraction.json')['papers'][0];pages=[];visual=[]
for p,note in notes:
    for n in note['page_observations']:
        num=n['page'];source=ex['page_texts'][num-1]
        assert n['text_read'] and n['observations'] and lock(R/source['path'])=={k:source[k] for k in ['path','bytes','sha256']}
        pages.append({'paper':'2604.14268v1','page':num,'status':'full_page_text_read','observations':n['observations'],'text':source,'note':p.relative_to(R).as_posix()})
        if n['visual_viewed']:visual.append({'page':num,'image':lock(C/'papers/rendered/world2-v1'/f'{num:03d}.png'),'note':p.relative_to(R).as_posix(),'status':'original_page_pixels_viewed'})
assert [p['page'] for p in pages]==list(range(1,45))
assert [p['page'] for p in visual]==[3,5,*range(7,38)]
ledger=R/'research/reading/hunyuan-world-pages-v1.jsonl'
with ledger.open('x',encoding='utf8') as f:
    for row in pages:f.write(json.dumps(row,ensure_ascii=False)+'\n')
save(D/'visual-reading.json',visual)
support=read(D/'support-reading.json');mapping={}
rootdoc=notes[0][1]['documents'][0]
mapping['README.md']={'status':'full_text_read','ranges':rootdoc['ranges'],'observations':rootdoc['observations']}
for key,status in [('full_documents','full_text_read'),('full_source_files','full_text_read'),('partial_source_files','partial_text_read')]:
    for row in support[key]:mapping[row['path']]={'status':status,**row}
sources=[]
for row in read(D/'acquisition-v1.json')+read(D/'acquisition-code-v1.json'):
    p=R/row['path'];assert lock(p)=={k:row[k] for k in ['path','bytes','sha256']}
    if row.get('git_blob'):
        b=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['git_blob']
    new=dict(row)
    if p.suffix=='.pdf':new['reading']={'status':'full_text_read','text_pages':44,'original_visual_pages':33,'page_ledger':ledger.relative_to(R).as_posix()}
    elif p.name.endswith('abstract.html'):new['reading']={'status':'identity_metadata_only','scope':'official arXiv identity/version checked via web; not full HTML read'}
    else:
        rel=p.relative_to(C/'HY-World-2.0').as_posix();new['reading']=mapping[rel];lines=len(p.read_text('utf8').splitlines());new['line_count']=lines
        if new['reading']['ranges']=='entire_file':new['reading']['ranges']=[[1,lines]]
        for start,end in new['reading']['ranges']:assert 1<=start<=end<=lines,(rel,start,end,lines)
        if new['reading']['status']=='full_text_read':
            assert set(i for a,b in new['reading']['ranges'] for i in range(a,b+1))==set(range(1,lines+1)),rel
    sources.append(new)
counts=collections.Counter(x['reading']['status'] for x in sources)
assert counts=={'full_text_read':8,'partial_text_read':3,'identity_metadata_only':1}
maps=[]
for name in ['README.md','DOCUMENTATION.md']:
    old=R/'.references/hunyuan-3d-primary-v1/HY-World-2.0'/name;new=C/'HY-World-2.0'/name
    assert old.read_bytes()==new.read_bytes()
    maps.append({'old':lock(old),'new':lock(new),'same_bytes':True,'credit':'one unique document; earlier download not full reading'})
save(D/'prior-cache-mapping.json',maps)
manifest={'version':'hunyuan-world-primary-v1','parent_commit':read(D/'start.json')['parent_commit'],'repository':read(D/'repository-pin.json'),
          'files':sources,'reading_counts':dict(counts),'metadata_locks':[lock(C/'head.json'),lock(C/'tree.json')],
          'text_pages':44,'original_visual_pages':33,'full_English_documents':4,'full_source_files':3,'partial_source_files':3,
          'visual_pages':visual,'page_ledger':lock(ledger),'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
          'new_Datawhale_credit':0,'new_neural_calls':0,'new_optimizer_updates':0,'full_model_runs':0}
save(R/'research/manifests/hunyuan-world-primary-v1.json',manifest)
print(json.dumps({'source_files':len(sources),'reading_counts':dict(counts),'pages':44,'visual_pages':33}))
