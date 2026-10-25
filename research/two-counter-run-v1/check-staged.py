from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def run(args):return subprocess.run(['git',*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def sha(raw):return hashlib.sha256(raw).hexdigest()
names=[n for n in run(['diff','--cached','--name-only','-z']).stdout.decode('utf8').split('\0') if n]
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','research/reading/two-counter-run-v1.md','research/reading/two-counter-run-v1.jsonl','research/manifests/two-counter-run-v1.json','research/two-counter-run-acceptance-v1.json'}
assert names and all(n.startswith(('labs/158-two-counter/','research/two-counter-run-v1/')) or n in singles for n in names)
assert not run(['diff','--name-only']).stdout.strip()
for n in names:
    raw=run(['show',':'+n]);assert raw.returncode==0 and raw.stdout==(R/n).read_bytes(),n
for f in json.loads((R/'research/two-counter-run-acceptance-v1.json').read_text(encoding='utf8'))['evidence']:assert sha((R/f['path']).read_bytes())==f['sha256']
for f in json.loads((D/'lab-source-lock.json').read_text(encoding='utf8'))['files']:assert sha((R/f['path']).read_bytes())==f['sha256']
for f in json.loads((D/'maintenance-update.json').read_text(encoding='utf8'))['files']:
    old=run(['show','cbceeca3c7de68ee16e71f6cdf1e699b11da5be8:'+f['path']]);assert old.returncode==0 and old.stdout==(R/f['before_path']).read_bytes()
check=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/two-counter-run-v1/before/**'])
assert check.returncode==0,(check.stdout[:1500],check.stderr[:1500])
assert not any(n.startswith('.references/') or n.endswith(('.pt','.env','.pem','.key')) for n in names)
record={'passed':True,'staged_files_verified':len(names),'stage_matches_worktree':True,'acceptance_and_lab_locks_unchanged':True,'upstream_snapshots_staged':False,'private_backup_only':True,'whitespace':'cr-at-eol; byte-exact before snapshots excluded'}
with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(record,ensure_ascii=False))
