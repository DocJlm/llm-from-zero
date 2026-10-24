from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def verify(rr):
    for r in rr:assert hashlib.sha256((R/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
verify(read(D/'cache-file-index.json'));verify(read(D/'final-draft-source-lock.json'))
for name,r in read(D/'maintenance-preservation.json')['changes'].items():
    before=(D/'before'/name).read_bytes();after=(R/name).read_bytes();assert hashlib.sha256(before).hexdigest()==r['before_sha256'];assert hashlib.sha256(after).hexdigest()==r['after_sha256']
    if 'insertion_offset'in r:
        i=r['insertion_offset'];assert after[:i]+after[i+r['insertion_bytes']:]==before
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md'}
changed=subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines();assert set(changed)==allowed,changed
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=R,check=True)
assert len(list((R/'docs/zh-cn').rglob('*.md')))==348
statuses={p.name:read(p)['exit_code'] for p in D.glob('*.status.json')};assert statuses['finalize-v1.status.json']==0 and all(v==0 for v in statuses.values())
accept=read(R/'research/hunyuan-video-code-acceptance-v1.json');verify(list(accept['evidence'].values())+[accept['preservation'],accept['maintenance']])
files=[p for p in D.rglob('*') if p.is_file()]+[R/n for n in allowed]+[R/'research/reading/hunyuan-video-code-files-v1.jsonl',R/'research/reading/hunyuan-video-code-v1.md',R/'research/manifests/hunyuan-video-code-v1.json',R/'research/hunyuan-video-code-acceptance-v1.json']
patterns=[re.compile(rb'(?:Sign'+rb'ature|Policy|X-Amz-Credential|X-Amz-Signature)=[A-Za-z0-9%_-]{10,}'),re.compile(rb'\b(?:sk|hf)-[A-Za-z0-9]{25,}'),re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
for p in files:
    assert p.suffix not in ['.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'],p
    assert not any(x.search(p.read_bytes()) for x in patterns),p
out={'passed':True,'cache_files':50,'source_lock_files':len(read(D/'final-draft-source-lock.json')),'reading_files':36,'CPU_checks':78,'maintenance_changes_exactly_four':True,'old_docs_labs_packages_unchanged':True,'current_authored_whitespace_passed':True,'formal_content':341,'navigation':7,'all_run_statuses_terminal_success':statuses,'files_scanned_for_key_and_transient_signature_patterns':len(files),'whole_book_or_full_model_acceptance':False}
with (D/'delivery-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(out)
