"""Check canonical package, preservation boundaries and the truth of stage metadata."""
from pathlib import Path
import ast, hashlib, json, subprocess, zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(rel):return json.loads((R/rel).read_bytes())
def check(rows):
    for x in rows:
        raw=(R/x['path']).read_bytes();assert len(raw)==x['bytes'] and hashlib.sha256(raw).hexdigest()==x['sha256'],x['path']
    return len(rows)
assert check(read('research/cola-companion-v1/lab-source-lock.json')['files'])==12
assert check(read('research/cola-companion-v1/before-lock.json')['files'])==411
content=read('research/cola-companion-v1/content-check.json')
for x in content['pages']:
    raw=(R/x['file']).read_bytes();assert len(raw)==x['bytes'] and hashlib.sha256(raw).hexdigest()==x['sha256']
summary=read('research/cola-companion-v1/production-summary.json');package=read(summary['canonical_package_record'])
assert summary['candidate_pages']==2 and summary['formal_content']==381 and summary['whole_goal_complete'] is False
assert package['passed'] and package['output_files_byte_identical']==6
archive=R/summary['canonical_archive'];assert hashlib.sha256(archive.read_bytes()).hexdigest()==package['zip']['sha256']
P=R/'labs/52-diffusion-language/cola-companion-v1'
with zipfile.ZipFile(archive) as z:
    assert len(z.namelist())==12
    for f in P.iterdir():
        if f.is_file():assert z.read('cola-companion-v1/'+f.name)==f.read_bytes()
manifest=read('labs/52-diffusion-language/cola-companion-v1/PACKAGE_MANIFEST.json')
for x in manifest['files']:
    raw=(P/x['path']).read_bytes();assert len(raw)==x['bytes'] and hashlib.sha256(raw).hexdigest()==x['sha256']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();now=(R/rel).read_bytes();at=old.index(b'\n')+1
    assert now.startswith(old[:at]) and now.endswith(old[at:])
    addition=now[at:len(now)-(len(old)-at)]
    assert addition.count('> **'.encode('utf-8'))==3 and 'Cola两候选与独立包'.encode('utf-8') in addition
rel='research/implementation-log.md';assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
rel='research/model-source-inbox.json';before=(D/'before'/rel).read_text('utf-8');after=(R/rel).read_text('utf-8')
def parts(text):
    pos=text.index('"family": "Seed"');begin=text.rfind('{',0,pos);obj,size=json.JSONDecoder().raw_decode(text[begin:])
    return text[:begin],obj,text[begin+size:]
a,old_seed,b=parts(before);c,new_seed,e=parts(after);assert a==c and b==e
for key in old_seed:
    if key not in ['state','next','entries','reading_records']:assert old_seed[key]==new_seed[key],key
for old,new in zip(old_seed['entries'],new_seed['entries']):
    if old['name']!='Seed-Coder与代码扩散':assert old==new
    else:
        for key in old:
            if key not in ['state','next']:assert old[key]==new[key]
assert len(new_seed['entries'])==len(old_seed['entries'])
assert new_seed['reading_records']==old_seed['reading_records']+['reading/cola-companion-v1.md']
changed=set(subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines())
assert changed=={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'},changed
assert len(list((R/'docs/zh-cn').rglob('*.md')))==388
for p in [*D.glob('*.py'),*P.glob('*.py')]:ast.parse(p.read_text('utf-8'),filename=str(p))
canonical=R/'research/cola-companion-v1/package-v2'
for p in canonical.glob('*.status.json'):
    s=json.loads(p.read_bytes());assert s['exit_code']==s['expected_exit_code'],p.name
assert package['analytic_numeric_tolerance_cases']==[
 {'condition':'roundoff','delta':1e-12,'expected_exit_code':0},
 {'condition':'wrong-value','delta':.1,'expected_exit_code':1}]
result={'passed':True,'formal_and_old_Lab52_hashes':411,'current_companion_hashes':12,
 'older_lab_hashes_checked_at_seal':718,'source_hashes_checked_at_seal':293,'candidate_pages':2,'answers':12,
 'strict_formulas':18,'source_zip_members':12,'external_byte_identical_outputs':6,
 'rehashed_report_tampering_rejected':10,'additional_numeric_tolerance_cases':2,
 'maintenance_history_and_other_families_preserved':True,'formal_markdown':388,
 'canonical_package':summary['canonical_archive'],'site_rebuild':False,'public_release':False,'goal_complete':False}
with (D/'verification-v1.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
