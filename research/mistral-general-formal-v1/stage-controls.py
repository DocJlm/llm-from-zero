from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def read(p):return json.loads(p.read_bytes())
assert git('rev-parse','HEAD').decode().strip()=='eef1faca59b15d78efc76ae99c2e76a5acd0b4dd'
assert not git('diff','--cached','--name-only').strip()
start=read(D/'start.json');sources=read(D/'build-v3-source-snapshot.json')['files']
for x in sources:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
assert read(D/'checkpoint-controls-v1.status.json')['exit_code']==0
mapping={rel:D/'before-controls-maintenance'/rel for rel in start['maintenance']}
for rel in ['docs/.vitepress/theme/components/RevisionLedgerLab.vue','docs/.vitepress/theme/components/mistral-general-lab.css']:mapping[rel]=D/'before-controls'/rel
mapping['research/mistral-general-formal-v1/amendments.md']=D/'before-controls-amendments.md'
old=read(D/'authoring-lock.json')
for x in old['files']+old['initial_browser_artifacts']:
 b=mapping.get(x['path'],R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md']:
 before=(D/'before-controls-maintenance'/rel).read_bytes();after=(R/rel).read_bytes()
 if rel.endswith('implementation-log.md'):assert after.startswith(before)
 else:assert after.endswith(before[before.index(b'\n')+1:])
assert (D/'amendments.md').read_bytes().startswith((D/'before-controls-amendments.md').read_bytes())
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
explicit=set(start['maintenance']+['docs/.vitepress/theme/components/RevisionLedgerLab.vue','docs/.vitepress/theme/components/mistral-general-lab.css'])
prefixes=['research/mistral-general-formal-v1/','output/playwright/mistral-general-formal-v1/']
allpaths=sorted(set(x.decode('utf8') for x in (git('diff','--name-only','-z')+git('ls-files','--others','--exclude-standard','-z')).split(b'\0') if x))
selected=[];deferred=[]
for path in allpaths:
 if path in explicit or any(path.startswith(p) for p in prefixes):selected.append(path)
 else:
  assert path.startswith('research/magistral-primary-v1/') or path=='research/reading/magistral-primary-v1.jsonl',path
  deferred.append(path)
for path in selected:
 assert (R/path).stat().st_size<100_000_000
 assert not any(x in {'.references','node_modules','__pycache__','.env','auth.json'} for x in Path(path).parts)
git('add','--',*selected)
for path in selected:assert git('show',':'+path)==(R/path).read_bytes(),path
assert not git('diff','--name-only').strip() and not git('diff','--cached','--diff-filter=D','--name-only').strip()
assert not git('ls-files','--','.references').strip()
r=subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,capture_output=True)
(D/'staged-controls-whitespace.log').write_bytes(r.stdout+r.stderr)
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/mistral-general-formal-v1/*.log'],cwd=R,check=True)
result={'passed':True,'staged_paths_before_report':selected,'staged_count_before_report':len(selected),'preserved_parallel_untracked_research':deferred,'old_lock_records_preserved_or_before_copy_verified':len(old['files'])+len(old['initial_browser_artifacts']),'source_snapshot_files':len(sources),'Lab_index_unchanged':67218,'raw_log_whitespace_check_exit_code':r.returncode,'current_production_acceptance':False}
with (D/'staging-controls-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/mistral-general-formal-v1/staged-controls-whitespace.log','research/mistral-general-formal-v1/staging-controls-check.json')
print(json.dumps({k:v for k,v in result.items() if k not in {'staged_paths_before_report','preserved_parallel_untracked_research'}}))
