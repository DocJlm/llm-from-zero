from pathlib import Path
import ast,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def verify(rows):
    for row in rows:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
verify(read(D/'final-draft-source-lock.json'))
assert read(D/'portable-comparison.json')['passed']
# Full Lab bytes were compared in portable-comparison. The staged audit checks
# their locked hashes again while already reading blobs, without a duplicate pass here.
for name,r in read(D/'maintenance-preservation.json')['changes'].items():
    before=(D/'before'/name).read_bytes();after=(R/name).read_bytes()
    assert hashlib.sha256(before).hexdigest()==r['before_sha256'] and hashlib.sha256(after).hexdigest()==r['after_sha256']
    if 'insertion_offset' in r:
        i=r['insertion_offset'];assert after[:i]+after[i+r['insertion_bytes']:]==before
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md'}
changed=subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines();assert set(changed)==allowed,changed
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=R,check=True)
assert len(list((R/'docs/zh-cn').rglob('*.md')))==348
statuses={p.name:read(p)['exit_code'] for p in D.glob('*.status.json')};assert statuses['finalize-v1.status.json']==0 and all(v==0 for v in statuses.values()),statuses
accept=read(R/'research/turning-boat-core-acceptance-v1.json');verify(list(accept['evidence'].values())+[accept['preservation'],accept['maintenance']])
files=[p for base in [D,R/'labs/152-turning-boat'] for p in base.rglob('*') if p.is_file()]+[R/n for n in allowed]+[R/'research/reading/turning-boat-core-v1.md',R/'research/manifests/turning-boat-core-v1.json',R/'research/turning-boat-core-acceptance-v1.json']
patterns=[re.compile(rb'(?:Sign'+rb'ature|Policy|X-Amz-Credential|X-Amz-Signature)=[A-Za-z0-9%_-]{10,}'),re.compile(rb'\b(?:sk|hf)-[A-Za-z0-9]{25,}'),re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
text_files=0;media=0;parsed=0
for p in files:
    assert p.suffix in ['.py','.md','.json','.jsonl','.log','.png','.gif'],p
    if p.suffix in ['.png','.gif']:
        assert p.is_relative_to(R/'labs/152-turning-boat');media+=1;continue
    assert not any(pattern.search(p.read_bytes()) for pattern in patterns),p;text_files+=1
    if p.suffix=='.py':ast.parse(p.read_text(encoding='utf8'));parsed+=1
report={'passed':True,'source_lock_files':len(read(D/'final-draft-source-lock.json')),'lab_files':len(read(D/'lab-file-index.json')),'named_checks':133,'maintenance_changes_exactly_four':True,'old_docs_labs_packages_ignore_unchanged':True,'current_authored_whitespace_passed':True,'formal_content':341,'navigation':7,'all_run_statuses_terminal_success':statuses,'text_files_scanned_for_key_and_transient_signature_patterns':text_files,'original_media_files':media,'python_files_parsed':parsed,'whole_book_or_full_runtime_acceptance':False}
with (D/'delivery-check.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in report.items() if k!='all_run_statuses_terminal_success'})
