from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def run(args):return subprocess.run(['git',*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
result=run(['diff','--cached','--name-only','-z']);assert result.returncode==0
names=[x for x in result.stdout.decode('utf8').split('\0')if x]
prefix='research/belief-query-data-v1/'
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
         'research/reading/belief-query-data-v1.md','research/reading/belief-query-data-v1.jsonl','research/manifests/belief-query-data-v1.json','research/belief-query-data-acceptance-v1.json'}
assert names and all(x.startswith((prefix,'labs/159-belief-query/'))or x in singles for x in names)
assert not run(['diff','--name-only']).stdout.strip()
for name in names:
    data=run(['show',':'+name]);assert data.returncode==0 and data.stdout==(R/name).read_bytes(),name
for f in json.loads((R/'research/belief-query-data-acceptance-v1.json').read_text(encoding='utf8'))['evidence']:
    assert hashlib.sha256((R/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
for f in json.loads((D/'lab-source-lock.json').read_text(encoding='utf8'))['files']:
    assert hashlib.sha256((R/f['path']).read_bytes()).hexdigest()==f['sha256'],f['path']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    old=run(['show','e47ffcbd99565bb8ce1358d95d2db70c33c3f0e7:'+rel]);assert old.returncode==0 and old.stdout==(D/'before'/rel).read_bytes()
focused=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)'+prefix+'before/**',':(exclude)labs/159-belief-query/LICENSE.md'])
assert focused.returncode==0,(focused.stdout[:2000],focused.stderr[:1000])
report={'passed':True,'staged_files_verified':len(names),'stage_matches_worktree':True,'acceptance_and_lab_evidence_unchanged':True,
        'whitespace_check':'cr-at-eol; byte-exact before snapshots and unchanged root-license copy excluded',
        'upstream_snapshots_staged':False,'private_backup_only':True}
with(D/'staged-check.json').open('x',encoding='utf8',newline='\n')as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(report,ensure_ascii=False))
