from pathlib import Path
import json,hashlib,collections
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-3d-paint-v1'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists();p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
rows=read(D/'acquisition-v1.json');ids={x['path']:x for x in read(D/'source-identities.json')};notes={x['path']:x for x in read(D/'reading-notes.json')['sources']}
assert len(rows)==13 and len(ids)==13
assert {x['path'] for x in rows}=={p.relative_to(R).as_posix() for p in C.rglob('*') if p.is_file()}
records=[]
for x in rows:
    p=R/x['path'];b=p.read_bytes();identity=ids[x['path']]
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==identity['git_blob']
    assert len(b)==x['bytes']==identity['bytes'] and lock(p)['sha256']==x['sha256']
    rel=p.relative_to(C).as_posix();n=notes.pop(rel,None);linecount=len(p.read_text('utf8').splitlines())
    row={**x,'git_identity':identity,'reading':'downloaded_not_read','line_count':linecount,'read_ranges':[],'observations':[]}
    if n:
        for a,z in n['ranges']:assert 1<=a<=z<=linecount
        if n['status']=='full_text_read':assert n['ranges']==[[1,linecount]]
        row.update(reading=n['status'],read_ranges=n['ranges'],observations=n['notes'],note_file='reading-notes.json')
    records.append(row)
assert not notes
old=R/'.references/hunyuan-3d-code-v1/Hunyuan3D-1/svrm/ldm/modules/rendering_neus/synthesizer.py'
prior=read(R/'research/manifests/hunyuan-3d-code-v1.json')
matched=next(x for x in prior['files'] if x['path']==old.relative_to(R).as_posix());assert matched['sha256']==lock(old)['sha256'] and matched['reading']=='full_text_read'
reuse={**lock(old),'reading':'previous_full_text_read_reused','new_full_read_credit':0,'previous_manifest':'research/manifests/hunyuan-3d-code-v1.json'}
manifest={'date':'2026-10-25','parent_commit':read(D/'start.json')['parent_commit'],'files':records,'reused_source':[reuse],
    'reading_counts':dict(collections.Counter(x['reading'] for x in records)),
    'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
    'source_notes':lock(D/'reading-notes.json'),'new_Datawhale_credit':0,'new_paper_reading_credit':0,
    'previous_license_reading':'research/hunyuan-3d-code-v1/reading-notes-01.json/licenses',
    'full_repository_or_PBR_read':False}
save(R/'research/manifests/hunyuan-3d-paint-v1.json',manifest)
j=R/'research/reading/hunyuan-3d-paint-v1.jsonl';assert not j.exists()
j.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in records+[reuse]),'utf8')
save(D/'reading-check.json',{'passed':True,'new_sources':13,'git_blobs_verified':13,'reading_counts':manifest['reading_counts'],'reused_full_read_credit':0})
print(json.dumps(read(D/'reading-check.json'),ensure_ascii=False))
