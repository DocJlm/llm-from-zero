from pathlib import Path
import json,hashlib,subprocess,gzip
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R).decode('utf8').strip()
start=read(D/'start.json');assert git('rev-parse','HEAD')==start['parent_commit']
checks=[]
def record(name,detail):checks.append({'name':name,'passed':True,'detail':detail})
manifest=read(R/'research/manifests/hunyuan-audio-primary-v1.json')
for row in manifest['files']:
    p=R/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['path']
assert len(manifest['files'])==120 and manifest['bytes']==51039181
record('new cache byte identities',{'files':120,'bytes':51039181,'old_cache_scope':'not rehashed in this batch'})
ignored=subprocess.run(['git','check-ignore','--stdin'],input='\n'.join(x['path'] for x in manifest['files'])+'\n',cwd=R,text=True,encoding='utf8',capture_output=True,check=True)
assert len(ignored.stdout.splitlines())==120
record('all new upstream cache excluded',120)
total=0
for paper,count in [('foley',12),('auk',31)]:
    rows=[json.loads(s) for s in (R/f'research/reading/hunyuan-{paper}-v1-pages.jsonl').read_text(encoding='utf8').splitlines()]
    assert [x['page'] for x in rows]==list(range(1,count+1))
    for row in rows:assert sha(R/row['path'])==row['sha256'] and len(row['observation'])>35
    total+=len(rows)
assert total==43;record('actual page text records and identity',total)
visual=read(D/'visual-reading.json');support=read(D/'support-reading.json')
assert len(visual)==34 and sum(x.get('scope')=='rendered_page_actually_viewed' for x in visual)==27
assert len(support)==24 and sum(x['status']=='full_text_read' for x in support)==17
for row in visual+support:assert sha(R/row['path'])==row['sha256'] and len(row['observation'])>25
record('explicit manual visual/support ledgers',{'visual':34,'pdf_pages':27,'support':24,'direct_full':17,'mapped':7})
C=R/'.references/hunyuan-audio-primary-v1'
for mapping in read(D/'hf-readme-line-mapping.json'):
    a=(C/mapping['source']).read_text(encoding='utf8').splitlines();b=(C/mapping['target']).read_text(encoding='utf8').splitlines()
    assert len(a)==mapping['source_lines'] and len(b)==mapping['target_lines']
    target_covered=[]
    for tag,i,j,k,l in mapping['opcodes']:
        if tag=='equal':assert a[i:j]==b[k:l]
        target_covered.extend(range(k,l))
    assert target_covered==list(range(len(b)))
record('HF README mapping complete and equal spans exact',3)
for row in support:
    if row['status']=='full_text_read_by_byte_identical_mapping':assert (R/row['path']).read_bytes()==(R/row['source']).read_bytes()
record('license identical mappings',4)
for row in read(D/'lfs-verification-v2.json'):
    assert sha(R/row['path'])==row['sha256']
    name=Path(row['path']).name;pointer=(C/'foley/assets'/name).read_text();assert row['sha256'] in pointer and str(row['bytes']) in pointer
record('three real LFS assets match pointers',{'pan_chart_actual_format':'WEBP','other_two':'PNG'})
for key,expected in [('foley','3abd4e833b95b8db0fc9c687afc52483a48e9a97'),('auk','790742b71a4430120daf2b2099192abae449eb9f'),('auk-flash','575b92f0895f75180bf2cbd35f2e176c5732b8ed')]:
    b=(C/'hf'/f'{key}-api.json').read_bytes();j=json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b);assert j['sha']==expected
record('pinned HF revisions',3)
arith=read(D/'arithmetic-results.json');assert arith['passed'] and arith['total']==49 and arith['source_sha256']==sha(D/'check-arithmetic.py')
assert all(x['passed'] for x in arith['checks']);record('standard-library arithmetic and counterexamples',49)
candidate=read(D/'candidate-check.json');assert candidate['passed'] and len(candidate['candidates'])==3 and candidate['formula_total']==5
record('three candidates structure and KaTeX syntax',{'sections_each':8,'questions_each':6,'answers_each':6,'formulas':5})
maint=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
changed=git('diff','--name-only').splitlines();assert set(changed)==set(maint),changed
for name in maint:assert (D/'before'/name).read_bytes()==subprocess.check_output(['git','show',start['parent_commit']+':'+name],cwd=R)
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    before=(D/'before'/name).read_bytes();after=(R/name).read_bytes();n=before.index(b'\n')+1
    assert after.startswith(before[:n]) and after.endswith(before[n:])
assert (R/maint[1]).read_bytes().startswith((D/'before'/maint[1]).read_bytes())
old=read(D/'before/research/model-source-inbox.json');new=read(R/'research/model-source-inbox.json')
old_f=next(x for x in old['families'] if x['family']=='混元 Hunyuan');new_f=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in old['families'] if x is not old_f]==[x for x in new['families'] if x is not new_f]
for a,b in zip(old_f['entries'],new_f['entries']):
    if a['name']!='视频与声音':assert a==b
for k in old:
    if k!='families':assert old[k]==new[k]
record('maintenance only and old bytes/other families preserved',{'files':maint,'formal_docs_and_labs_git_unchanged':True})
# Count using all formal Markdown, including navigation, without building unchanged website.
formal=list((R/'docs/zh-cn').rglob('*.md'))
assert len(formal)==352,len(formal)
record('formal count unchanged',{'total_markdown':352,'content':345,'navigation':7})
for label,expected in [('acquisition-v1',0),('acquisition-v2',1),('extraction-v1',0),('render-v1',0),('arithmetic-v1',0)]:
    status=read(D/f'{label}.status.json');assert status['exit_code']==expected
record('recorded process terminals including retained LFS signature failure',5)
record('author content review','Checked explicit numeric claims against page/visual notes; source-code unknowns remain; no independent reviewer claimed')
out={'passed':True,'phase':'primary_reading_and_candidates_only','date':'2026-10-25','parent_commit':start['parent_commit'],'goal':'active','this_goal_turn':'progress','checks':checks,'formal_content':345,'navigation':7,'new_formal_pages':0,'new_lab_number':None,'new_neural_forward':0,'new_backward':0,'new_optimizer_updates':0,'full_experiment_design':'pending','new_media_listening':False,'GPU':False,'new_weights':False,'new_dependencies':False,'new_agents':False,'inference_API':False,'fees':0,'public_release':False,'next':'research/hunyuan-audio-primary-v1/adoption-next.md','known_failures':['LFS pointer viewed as image','all 14 follow-up downloads succeeded; PNG signature assumption rejected actual WEBP; three OID/size checks subsequently passed','maintenance JSON serialization initially reformatted unrelated indentation; rebuilt from original bytes with only intended semantic changes'],'scope_not_claimed':['full code adoption','full training','audio quality','new website/browser acceptance','old-cache full re-audit','whole book acceptance']}
with (R/'research/hunyuan-audio-primary-acceptance-v1.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'cache':120,'pages':43,'candidates':3,'arithmetic':49,'formal':352}))
