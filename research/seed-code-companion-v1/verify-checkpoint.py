from pathlib import Path
import ast,hashlib,json,re,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name;BASE='b377ad5b7ae1ff112796ff147a4ed8dbf01cae37'
def read(p):return json.loads((R/p).read_bytes())
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}
changed=set(subprocess.check_output(['git','diff','--name-only',BASE],cwd=R,text=True).splitlines());assert changed==allowed,changed
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    old=(D/'before'/rel).read_bytes();new=(R/rel).read_bytes();at=old.index(b'\n')+1;assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
old=read(f'research/{N}/before/research/model-source-inbox.json');new=read('research/model-source-inbox.json')
for obj in [old,new]:obj['families']=[x for x in obj['families'] if x['family']!='Seed']
assert old==new
content=read(f'research/{N}/content-check.json');assert content['passed'] and content['strict_formulas']==6
for page in content['pages']:assert hashlib.sha256((R/page['file']).read_bytes()).hexdigest()==page['sha256']
assert len(content['pages'])==3 and all(x['sections']==8 and x['answers']==6 for x in content['pages'])
lock=read(f'research/{N}/lab-source-lock.json');assert len(lock['files'])==26
for row in lock['files']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
pack=read(f'research/{N}/package-check.json');archive=R/pack['archive'];assert hashlib.sha256(archive.read_bytes()).hexdigest()==pack['archive_sha256']
with zipfile.ZipFile(archive) as z:
    assert len(z.namelist())==13;rows=json.loads(z.read('SHA256SUMS.json'));assert len(rows)==12
    for name,row in rows.items():assert hashlib.sha256(z.read(name)).hexdigest()==row['sha256']
assert len(pack['identical_output_files'])==7 and len(pack['semantic_tampers_rejected'])==8 and pack['overwrite_refused']
assert all(x['returncode']!=0 and x['hash_recomputed'] for x in pack['semantic_tampers_rejected'])
links=[]
for p in [R/f'research/reading/{N}.md',D/'adoption-next.md']:
    text=p.read_text('utf8');assert '\ufffd' not in text
    for href in re.findall(r'\]\(([^)]+)\)',text):
        if href.startswith(('https:','http:','#')):continue
        assert (p.parent/href).is_file(),(p,href);links.append(href)
for p in list(D.glob('*.py'))+list((R/'labs/34-data-pipeline/seed-code-companion-v1').glob('*.py')):ast.parse(p.read_text('utf8'),filename=str(p))
s=read(f'research/{N}/summary.json');assert s['formal_content']==377 and s['navigation']==7 and s['new_full_paper_credit']==s['new_Datawhale_credit']==0
assert s['model_calls']==s['training_runs']==s['GPU_runs']==0 and not s['public_release'] and not s['whole_goal_complete']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==384
assert not subprocess.check_output(['git','ls-files','.references'],cwd=R).strip()
report={'status':'passed','candidate_pages':3,'companion_files_hashed':26,'archive_members':13,'package_checksum_members':12,'maintenance_local_links':len(links),'old_tracked_changes_only':sorted(changed),'old_maintenance_bytes_preserved':True,'non_Seed_inbox_preserved':True,'formal_markdown_files':384,'site_build_required':False,'model_calls':0,'whole_goal_complete':False,'public_release':False}
with (D/'verification-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
