from pathlib import Path
import collections,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def run(args):return subprocess.run(['git',*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def sha(b):return hashlib.sha256(b).hexdigest()
result=run(['diff','--cached','--name-only','-z']);assert result.returncode==0
names=[x for x in result.stdout.decode('utf8').split('\0') if x]
prefix='research/seed-modern-primary-v1/'
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
         'research/reading/seed-modern-primary-v1.md','research/reading/seed-modern-primary-v1.jsonl','research/manifests/seed-modern-primary-v1.json','research/seed-modern-primary-acceptance-v1.json'}
assert names and all(x.startswith(prefix) or x in singles for x in names)
assert not run(['diff','--name-only']).stdout.strip()
for name in names:
    entry=run(['show',':'+name]);assert entry.returncode==0 and entry.stdout==(R/name).read_bytes(),name
for f in json.loads((R/'research/seed-modern-primary-acceptance-v1.json').read_text(encoding='utf8'))['evidence']:
    assert sha((R/f['path']).read_bytes())==f['sha256'],f['path']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    old=run(['show','22fb6b6a060b2b261b04953365f198c5e23ff096:'+rel]);assert old.returncode==0
    assert old.stdout==(D/'before'/rel).read_bytes()
ws=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check']);warnings=[]
for line in ws.stdout.decode('utf8').splitlines():
    m=re.match(r'^(.+):(\d+): (trailing whitespace\.|new blank line at EOF\.|space before tab in indent\.)$',line)
    if m:
        name=m.group(1);assert name.startswith(prefix+'before/'),line
        warnings.append({'path':name,'line':int(m.group(2)),'kind':m.group(3)})
assert ws.returncode in [0,2] or (ws.returncode==1 and warnings)
focused=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)'+prefix+'before/**'])
assert focused.returncode==0,(focused.stdout[:1600],focused.stderr[:1600])
report={'passed':True,'staged_files_verified':len(names),'stage_matches_worktree':True,'acceptance_evidence_unchanged':True,
        'authored_content_whitespace_check':'passed with cr-at-eol; exact before snapshots excluded after byte verification',
        'preserved_evidence_whitespace_warnings':dict(collections.Counter(x['path'] for x in warnings)),
        'upstream_snapshots_staged':False,'private_backup_only':True}
with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(report,ensure_ascii=False))
