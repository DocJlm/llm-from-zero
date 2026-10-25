from pathlib import Path
import collections,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def run(args):return subprocess.run(['git',*args],cwd=R,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
def sha(b):return hashlib.sha256(b).hexdigest()
staged=run(['diff','--cached','--name-only','-z']);assert staged.returncode==0
names=[x for x in staged.stdout.decode('utf8').split('\0') if x]
prefix='research/seed-oss-primary-v1/'
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','research/reading/seed-oss-primary-v1.md','research/reading/seed-oss-primary-v1.jsonl','research/manifests/seed-oss-primary-v1.json','research/seed-oss-primary-acceptance-v1.json'}
assert all(x.startswith(prefix) or x in singles for x in names)
assert not run(['diff','--name-only']).stdout.strip()
for name in names:
    entry=run(['show',':'+name]);assert entry.returncode==0 and entry.stdout==(R/name).read_bytes(),name
for row in json.loads((R/'research/seed-oss-primary-acceptance-v1.json').read_text(encoding='utf8'))['evidence']:
    assert sha((R/row['path']).read_bytes())==row['sha256'],row['path']
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
    old=run(['show','ac880faf08bcad7c60799e385872e49eb627bcc8:'+rel]);assert old.returncode==0
    assert old.stdout==(D/'before'/rel).read_bytes()
# Preserve CRLF bytes and exact historical snapshots/diff context. Do not reformat evidence to silence whitespace checks.
all_ws=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check'])
warnings=[]
for line in all_ws.stdout.decode('utf8').splitlines():
    m=re.match(r'^(.+):(\d+): (trailing whitespace\.|new blank line at EOF\.|space before tab in indent\.)$',line)
    if m:
        name=m.group(1);assert name.startswith(prefix+'before/') or name==prefix+'readme-differences.txt',line
        warnings.append({'path':name,'line':int(m.group(2)),'kind':m.group(3)})
assert all_ws.returncode in [0,2] or (all_ws.returncode==1 and warnings)
focused=run(['-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)'+prefix+'before/**',':(exclude)'+prefix+'readme-differences.txt'])
assert focused.returncode==0,(focused.stdout[:1500],focused.stderr[:1500])
byfile=dict(collections.Counter(x['path'] for x in warnings))
report={'passed':True,'staged_files_verified':len(names),'stage_matches_worktree':True,'acceptance_evidence_unchanged':True,'initial_plain_diff_check':'failed because * -text preserves CRLF and exact evidence bytes; output was too large and truncated; bounded check used below',
 'authored_content_whitespace_check':'passed with cr-at-eol; exact before snapshots and raw unified diff excluded after byte checks',
 'preserved_evidence_whitespace_warnings':byfile,'upstream_snapshots_staged':False,'private_backup_only':True}
with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(report,ensure_ascii=False))
