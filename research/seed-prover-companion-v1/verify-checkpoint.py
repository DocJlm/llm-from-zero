from pathlib import Path
from urllib.parse import unquote
import ast,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='10d52aad1a0c3ece2b3a2e2b788f21e79b20d25b';L=R/'labs/63-answer-verifiers/proof-search-v1'
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
        if 'bytes' in x:assert len(raw)==x['bytes'],x['path']
    return len(rows)
assert check(read(f'research/{N}/protected-files.json'))==459
lock=read(f'research/{N}/lab-lock.json');assert check(lock['files'])==36
assert {x['path'] for x in lock['files']}=={p.relative_to(R).as_posix() for p in L.rglob('*') if p.is_file()}
m=read(f'research/manifests/{N}.json');assert m['lab_files']==lock['files'];check(m['candidates']);check([m['canonical_package']])
source_count=0
for row in m['inherited_source_manifests']:
    old=read(row['manifest']);n=check(old['primary_sources']+old['derived_files']);assert n==row['records_rehashed'];source_count+=n
assert source_count==349
summary=read(f'research/{N}/production-summary.json');assert summary['new_formal_pages']==0 and not summary['whole_goal_complete']
package=read(summary['canonical_package_qa']);assert package['status']=='passed' and package['members']==37
assert package['v2_reference_replay']['search_results_replayed']==2048
with zipfile.ZipFile(R/summary['canonical_package']) as z:
    assert len(z.namelist())==37 and 'LICENSE.md' in z.namelist()
    for name,row in package['files'].items():
        raw=z.read(name);assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
    for p in L.iterdir():
        if p.is_file():assert z.read(p.name)==p.read_bytes()
    for p in (L/'configs').glob('*.json'):assert z.read('configs/'+p.name)==p.read_bytes()
oldpackage=read(f'research/{N}/package-qa-v1.json')
assert oldpackage['reference_and_code_members_unchanged']
assert all(x['exit_code']==x['expected_exit'] for x in oldpackage['commands'])
assert len(oldpackage['stable_full_run_files'])==len(oldpackage['stable_resume_files'])==6
assert package['unchanged_v1_payload_members']==35
content=read(f'research/{N}/content-check.json');assert content['strict_formulas']==5 and content['candidate_local_links']==9
for page in content['pages']:
    check([{'path':page['file'],'bytes':page['bytes'],'sha256':page['sha256']}])
assert sum(x['answers'] for x in content['pages'])==18
assert sum(x['sections'] for x in content['pages'])==34
for label in ['tests-v1','cpu-v1','replay-v1','sweep-v1','package-qa-v1','package-v2','teaching-v1','seal-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code']==0,label
assert read(f'research/{N}/budget-sweep-v1.json')['results']==8192
assert read(f'research/{N}/teaching-evidence-v1.json')['status']=='passed'
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();now=(R/rel).read_bytes();at=old.index(b'\n')+1
    assert now.startswith(old[:at]) and now.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
def parts(raw):
    txt=raw.decode('utf-8');pos=txt.index('"family": "Seed"');start=txt.rfind('{',0,pos)
    obj,length=json.JSONDecoder().raw_decode(txt[start:]);return txt[:start],obj,txt[start+length:]
a,old,b=parts((D/'before/research/model-source-inbox.json').read_bytes())
c,new,e=parts((R/'research/model-source-inbox.json').read_bytes());assert a==c and b==e
for key in old:
    if key not in ['entries','state','next','reading_records']:assert old[key]==new[key],key
for entry in old['entries']:
    match=next(x for x in new['entries'] if x['name']==entry['name'])
    if entry['name']!='Seed-Prover与形式化数学':assert entry==match
    else:
        for key in entry:
            if key not in ['state','next']:assert entry[key]==match[key],key
assert new['reading_records']==old['reading_records']+[f'reading/{N}.md']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==390
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
links=0
for p in [R/f'research/reading/{N}.md',D/'adoption-next.md']:
    text=p.read_text('utf-8');assert '\ufffd' not in text
    for href in re.findall(r'\]\(([^)]+)\)',text):
        if href.startswith(('http:','https:','#')):continue
        assert (p.parent/unquote(href.split('#')[0])).is_file(),(p,href);links+=1
for p in [*D.glob('*.py'),*L.glob('*.py')]:ast.parse(p.read_text('utf-8'),filename=str(p))
out={'status':'passed','candidates':3,'sections':34,'answers':18,'strict_formulas':5,'candidate_local_links':9,
 'maintenance_local_links':links,'lab_files':36,'worlds':1024,'independent_assignments_per_full_reference':524288,
 'baseline_results':2048,'budget_variant_results':8192,'unit_tests':12,'small_world_comparisons':5376,
 'package_members':37,'package_sha256':package['sha256'],'external_stable_files':6,'resume_stable_files':6,
 'protected_files':459,'prior_source_records':349,'maintenance_history_preserved':True,'other_families_preserved':True,
 'formal_markdown':390,'formal_content':383,'navigation':7,'source_snapshots_tracked':False,
 'new_paper_credit':0,'new_Datawhale_credit':0,'Lean_compilations':0,'model_calls':0,'training_runs':0,
 'site_rebuild':False,'browser_acceptance':False,'public_release':False,'whole_goal_complete':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(out,ensure_ascii=False,indent=2))
