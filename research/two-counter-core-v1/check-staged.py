from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def run(args):return subprocess.run(['git',*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def sha(raw):return hashlib.sha256(raw).hexdigest()
names=[n for n in run(['diff','--cached','--name-only','-z']).stdout.decode('utf8').split('\0') if n]
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/reading/two-counter-core-v1.md','research/reading/two-counter-core-v1.jsonl','research/manifests/two-counter-core-v1.json','research/two-counter-core-acceptance-v1.json'}
assert names and all(n.startswith(('labs/158-two-counter/','research/two-counter-core-v1/')) or n in singles for n in names)
assert not run(['diff','--name-only']).stdout.strip()
for name in names:
    raw=run(['show',':'+name]);assert raw.returncode==0 and raw.stdout==(R/name).read_bytes(),name
for f in json.loads((R/'research/two-counter-core-acceptance-v1.json').read_text(encoding='utf8'))['evidence']:assert sha((R/f['path']).read_bytes())==f['sha256'],f['path']
for f in json.loads((D/'lab-source-lock.json').read_text(encoding='utf8'))['files']:assert sha((R/f['path']).read_bytes())==f['sha256']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','labs/158-two-counter/README.md']:
    raw=run(['show','afa077609f0bffab6caf54db3b69975dec3ae521:'+rel]);assert raw.returncode==0 and raw.stdout==(D/'before'/rel).read_bytes()
result=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/two-counter-core-v1/before/**'])
assert result.returncode==0,(result.stdout[:1500],result.stderr[:1500])
weights=[n for n in names if n.endswith('.pt')];assert len(weights)==5 and all(n.startswith('labs/158-two-counter/neural-runs/core-v1/') for n in weights)
report={'passed':True,'staged_files_verified':len(names),'stage_matches_worktree':True,'acceptance_and_lab_evidence_unchanged':True,
 'own_CPU_training_checkpoint_files':weights,'upstream_snapshots_staged':False,'private_backup_only':True,'whitespace_check':'cr-at-eol; byte-exact before snapshots excluded'}
with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in report.items() if k!='own_CPU_training_checkpoint_files'},ensure_ascii=False))
