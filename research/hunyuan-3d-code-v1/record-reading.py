from pathlib import Path
import json,hashlib,collections,datetime
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-3d-code-v1'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,data):
    assert not p.exists(),p
    p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
rows=[]
for filename in ['acquisition-v1.json','acquisition-extra-v1.json','acquisition-configs-v1.json','acquisition-geometry-extra-v1.json']:
    rows.extend(read(D/filename))
assert len(rows)==len({r['path'] for r in rows})
assert {r['path'] for r in rows}=={p.relative_to(R).as_posix() for p in C.rglob('*') if p.is_file()}
ids={}
for f in ['selected-identities.json','extra-identities.json','geometry-extra-identities.json']:
    for x in read(D/f):
        b=(R/x['path']).read_bytes()
        assert len(b)==x['bytes']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['git_blob']
        ids[x['path']]=x
notes={}
for f in ['reading-notes-01.json','reading-notes-02.json']:
    for x in read(D/f)['sources']:
        key=x['path']
        if key in notes:
            old=notes[key]
            x={**x,'notes':old['notes']+x['notes'],'note_files':old['note_files']+[f]}
        else:x={**x,'note_files':[f]}
        notes[key]=x
records=[]
for x in rows:
    actual=lock(R/x['path']);assert actual['sha256']==x['sha256'] and actual['bytes']==x['bytes'],x['path']
    path=(R/x['path']).relative_to(C).as_posix()
    n=notes.pop(path,None)
    linecount=len((R/x['path']).read_text('utf8').splitlines())
    row={**x,'reading':'downloaded_not_read','line_count':linecount,'read_ranges':[],'observations':[]}
    if x['path'] in ids:row['git_identity']=ids[x['path']]
    if n:
        for a,b in n['ranges']:assert 1<=a<=b<=linecount,(path,a,b,linecount)
        row.update(reading=n['status'],read_ranges=n['ranges'],observations=n['notes'],note_files=n['note_files'])
        if 'mapping' in n:row['mapping']=n['mapping']
        if n['status'].startswith('full_text'):
            assert n['ranges']==[[1,linecount]],(path,n['ranges'],linecount)
    elif path.startswith('hf/') and path.endswith('.json'):
        row['reading']='identity_metadata_only'
    records.append(row)
assert not notes,notes.keys()
licenses=[]
for repo,filename,status in [('Hunyuan3D-1','LICENSE.txt','full_text_read'),('Hunyuan3D-2','LICENSE','full_text_read'),('Hunyuan3D-2.1','LICENSE','full_text_via_mapping')]:
    p=R/'.references/hunyuan-3d-primary-v1'/repo/filename
    x={**lock(p),'reading':status,'read_ranges':[[1,len(p.read_text('utf8').splitlines())]],'notes_in':'reading-notes-01.json/licenses'}
    if repo=='Hunyuan3D-2.1':x['mapping']='license-21-differences.json'
    licenses.append(x)
counts=dict(collections.Counter(x['reading'] for x in records))
manifest={'date':'2026-10-25','parent_commit':read(D/'start.json')['parent_commit'],'files':records,'prior_cache_licenses_now_read':licenses,
          'new_cache_files':len(records),'git_blob_verified_files':len(ids),'reading_counts_new_cache':counts,
          'license_counts':dict(collections.Counter(x['reading'] for x in licenses)),
          'external_partial_document':read(D/'reading-notes-01.json')['external_document_partial'],
          'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
          'new_Datawhale_credit':0,'full_repository_read':False,'texture_code_read':False,'model_execution_evidence':'research/hunyuan-3d-code-v1/geometry-checks-v1.json',
          'reading_notes':[lock(D/'reading-notes-01.json'),lock(D/'reading-notes-02.json')]}
save(R/'research/manifests/hunyuan-3d-code-v1.json',manifest)
j=R/'research/reading/hunyuan-3d-code-v1.jsonl';assert not j.exists()
j.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records+licenses),'utf8')
save(D/'reading-check.json',{'passed':True,'new_cache_files':len(records),'git_blob_verified':len(ids),'reading_counts':counts,'prior_cache_licenses':3,'new_Datawhale_credit':0})
print(json.dumps(read(D/'reading-check.json'),ensure_ascii=False))
