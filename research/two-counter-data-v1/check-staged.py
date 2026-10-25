from pathlib import Path
import collections,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def run(args):return subprocess.run(['git',*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def sha(raw):return hashlib.sha256(raw).hexdigest()
names=[n for n in run(['diff','--cached','--name-only','-z']).stdout.decode('utf8').split('\0') if n]
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/reading/two-counter-data-v1.md','research/reading/two-counter-data-v1.jsonl','research/manifests/two-counter-data-v1.json','research/two-counter-data-acceptance-v1.json'}
assert names and all(n.startswith(('labs/158-two-counter/','research/two-counter-data-v1/')) or n in singles for n in names)
assert not run(['diff','--name-only']).stdout.strip()
for name in names:
    data=run(['show',':'+name]);assert data.returncode==0 and data.stdout==(R/name).read_bytes(),name
accept=json.loads((R/'research/two-counter-data-acceptance-v1.json').read_text(encoding='utf8'))
for f in accept['evidence']:assert sha((R/f['path']).read_bytes())==f['sha256'],f['path']
for f in json.loads((D/'lab-source-lock.json').read_text(encoding='utf8'))['files']:assert sha((R/f['path']).read_bytes())==f['sha256']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    raw=run(['show','122772380892b2d99cb6841b2429bd4a42fe0899:'+rel]);assert raw.returncode==0 and raw.stdout==(D/'before'/rel).read_bytes()
check=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/two-counter-data-v1/before/**',':(exclude)research/two-counter-data-v1/before-policy-fix/**'])
assert check.returncode==0,(check.stdout[:1000],check.stderr[:1000])
record={'passed':True,'staged_files_verified':len(names),'stage_matches_worktree':True,'acceptance_and_lab_evidence_unchanged':True,
 'new_content_whitespace_check':'passed with cr-at-eol; byte-exact historical snapshots excluded','upstream_snapshots_staged':False,'private_backup_only':True}
with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(record,ensure_ascii=False))
