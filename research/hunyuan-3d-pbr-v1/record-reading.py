from pathlib import Path
import json,hashlib,collections
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-3d-pbr-v1'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists();p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
rows=read(D/'acquisition-v1.json')+read(D/'acquisition-extra-v1.json')
ids={x['path']:x for x in read(D/'source-identities.json')+read(D/'extra-identities.json')}
notes=read(D/'reading-notes.json');nmap={x['path']:x for x in notes['sources']}
assert len(rows)==25 and len(ids)==20
assert {x['path'] for x in rows}=={p.relative_to(R).as_posix() for p in C.rglob('*') if p.is_file()}
records=[]
for x in rows:
    p=R/x['path'];b=p.read_bytes();assert len(b)==x['bytes'] and lock(p)['sha256']==x['sha256']
    rel=p.relative_to(C).as_posix();n=nmap.pop(rel,None);linecount=len(p.read_text('utf8').splitlines())
    row={**x,'reading':'downloaded_not_read','line_count':linecount,'read_ranges':[],'observations':[]}
    if x['path'] in ids:
        ident=ids[x['path']];assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==ident['git_blob'];row['git_identity']=ident
    if n:
        for a,z in n['ranges']:assert 1<=a<=z<=linecount,(rel,a,z,linecount)
        if n['status']=='full_text_read':assert n['ranges']==[[1,linecount]]
        row.update(reading=n['status'],read_ranges=n['ranges'],observations=n['notes'],note_file='reading-notes.json')
    elif rel==notes['external_partial_read']['path']:
        row.update(reading='partial_web_text_read',web_scope=notes['external_partial_read'],observations=[notes['external_partial_read']['notes']])
    records.append(row)
assert not nmap
manifest={'date':'2026-10-25','parent_commit':read(D/'start.json')['parent_commit'],'files':records,
 'reading_counts':dict(collections.Counter(x['reading'] for x in records)),'git_blob_files':20,'HF_config_files':4,'external_HTML':1,
 'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],'source_notes':lock(D/'reading-notes.json'),
 'new_Datawhale_credit':0,'new_paper_full_read_credit':0,'prior_shape_reading':'research/reading/hunyuan-3d-code-v1.md',
 'prior_paper_reading':'research/reading/hunyuan-3d-primary-v1.md','previous_license_reading':'research/hunyuan-3d-code-v1/reading-notes-01.json/licenses',
 'full_repository_read':False,'complete_training_or_GLB_export_verified':False}
save(R/'research/manifests/hunyuan-3d-pbr-v1.json',manifest)
p=R/'research/reading/hunyuan-3d-pbr-v1.jsonl';assert not p.exists();p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records),'utf8')
save(D/'reading-check.json',{'passed':True,'new_sources':25,'Git_blob_verified':20,'reading_counts':manifest['reading_counts'],'new_Datawhale_credit':0})
print(json.dumps(read(D/'reading-check.json'),ensure_ascii=False))
