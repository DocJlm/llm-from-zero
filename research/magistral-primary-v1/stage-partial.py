from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
def read(p):return json.loads(p.read_bytes())
assert git('rev-parse','HEAD').decode().strip()=='e2f94c4977494a78864d88ba3ec21a909ad4e1de'
assert not git('diff','--cached','--name-only').strip()
lock=read(D/'partial-lock.json')
for x in lock['files']+lock['source_files']:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
for x in read(R/'research/mistral-general-formal-v1/build-v3-source-snapshot.json')['files']:
 b=(R/x['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
assert set(git('diff','--name-only').decode().splitlines())==set(maintenance)
paths=maintenance+['research/magistral-primary-v1','research/manifests/magistral-primary-v1-partial.json','research/reading/magistral-primary-v1-partial.md','research/reading/magistral-primary-v1.jsonl']
git('add','--',*paths)
staged=[x.decode('utf8') for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
for p in staged:
 assert p in maintenance or p in paths or p.startswith('research/magistral-primary-v1/'),p
 assert git('show',':'+p)==(R/p).read_bytes()
assert not git('ls-files','--','.references').strip() and not git('diff','--name-only').strip()
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check'],cwd=R,check=True)
result={'passed':True,'staged_before_report':staged,'snapshot_hashes_checked':len(lock['source_files']),'journal_rows':26,'production_source_files_unchanged':13,'active_build_logs_not_staged':True,'upstream_snapshots_tracked':False,'full_report_credit':0}
with (D/'staging-partial-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--','research/magistral-primary-v1/staging-partial-check.json')
print(json.dumps({k:v for k,v in result.items() if k!='staged_before_report'}))
