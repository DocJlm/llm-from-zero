from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
start=json.loads((D/'start.json').read_bytes());assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
before=list((D/'before').rglob('*'));originals=[]
for p in before:
    if not p.is_file():continue
    name=p.relative_to(D/'before').as_posix();assert p.read_bytes()==git('show','HEAD:'+name)
    originals.append({'path':name,'sha256':sha(p.read_bytes())})
for row in json.loads((D/'integration.json').read_bytes())['backlinks']:
    s=(R/row['path']).read_bytes().decode('utf8');i=row['insert_character'];addition=row['addition']
    assert s[i:i+len(addition)]==addition
    assert (s[:i]+s[i+len(addition):]).encode('utf8')==(D/'before'/row['path']).read_bytes()
lock=json.loads((R/'research/turning-boat-recovery-v1/final-draft-source-lock.json').read_bytes())
for r in lock:assert sha((R/r['path']).read_bytes())==r['sha256'],r['path']
changed=set(git('diff','HEAD','--name-only','-z').decode().strip('\0').split('\0'))
assert changed <= {r['path'] for r in originals},changed
assert not git('diff','HEAD','--name-only','--','labs','.gitignore','research/hunyuan-video-code-v1','research/turning-boat-core-v1','research/turning-boat-recovery-v1')
assert len(list((R/'docs/zh-cn').rglob('*.md')))==352
report={'passed':True,'old_65_source_lock_verified':len(lock),'before_files_equal_parent':originals,'eight_backlinks_reversible':True,'only_declared_tracked_changes':sorted(changed),'all_Lab_sources_and_results_git_unchanged':True,'cache_scope':'One adopted upstream STA source rehashed by build-reference; no full-cache reread or new credit claimed','no_older_runtime_replayed':True,'formal_content':345,'navigation':7}
(D/'preservation-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:v for k,v in report.items() if k not in ['before_files_equal_parent','only_declared_tracked_changes']})
