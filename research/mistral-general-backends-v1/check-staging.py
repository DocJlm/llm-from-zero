from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
allowed={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','research/manifests/mistral-general-backends-v1.json','research/mistral-general-backends-acceptance-v1.json','research/reading/mistral-general-backends-v1.jsonl','research/reading/mistral-general-backends-v1.md'}
paths=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
assert paths and all(p in allowed or p.startswith('research/mistral-general-backends-v1/') for p in paths)
assert not git('ls-files','--','.references').strip()
assert not any(p.endswith(('.jinja','.safetensors','.bin','.pt','.zip')) and not p.endswith('-index.bin') for p in paths)
assert not git('-c','core.whitespace=cr-at-eol','diff','--cached','--check').strip()
lock=json.loads((D/'check-lock.json').read_text('utf8'))
for x in lock['files']+lock['source_files']+lock['reused_reading_sources']:
 b=(R/x['path']).read_bytes();assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],x['path']
record_path=(D/'staging-check.json').relative_to(R).as_posix()
out={'passed':True,'staged_files_including_this_record':len(set(paths)|{record_path}),'source_snapshots_staged':False,'private_repo_checked_via_GitHub_API_on':'2026-10-29','private':True,'has_pages':False,'locked_project_files':len(lock['files']),'verified_source_files':len(lock['source_files']),'CRLF_policy':'cr-at-eol for diff check; existing bytes preserved','whole_goal_complete':False}
(D/'staging-check.json').write_text(json.dumps(out,indent=2)+'\n','utf8');print(json.dumps(out))
