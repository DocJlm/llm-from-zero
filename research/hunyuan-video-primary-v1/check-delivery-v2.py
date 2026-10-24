from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-video-primary-v1'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(rows):
    for r in rows:assert sha(R/r['path'])==r['sha256'],r['path']
verify(read(D/'cache-file-index.json'));verify(read(D/'final-draft-source-lock.json'))
for name,r in read(D/'maintenance-preservation-v2.json')['changes'].items():
    after=(R/name).read_bytes();before=(D/'before'/name).read_bytes();assert hashlib.sha256(after).hexdigest()==r['after_sha256'];assert hashlib.sha256(before).hexdigest()==r['before_sha256']
    if 'insertion_offset'in r:
        pos=r['insertion_offset'];assert after[:pos]+after[pos+r['insertion_bytes']:]==before
for name in ['hf-readme-line-mapping.json','license-notice-line-mapping.json']:
    for mapping in read(D/name):
        if 'key'in mapping:
            a=(C/mapping['key']/'README.md').read_text(encoding='utf8').splitlines();b=(C/mapping['key']/'hf/README.md').read_text(encoding='utf8').splitlines();ak,bk='github_lines','hf_lines'
        else:
            a=(C/mapping['source']).read_text(encoding='utf8').splitlines();b=(C/mapping['target']).read_text(encoding='utf8').splitlines();ak,bk='source_lines','target_lines'
        covered=[]
        for op in mapping['mapping']:
            i,j=op[ak];k,l=op[bk];covered+=list(range(k-1,l))
            if op['tag']=='equal':assert a[i-1:j]==b[k-1:l]
        assert covered==list(range(len(b)))
assert sum(not r['valid_strict_JSON'] for r in read(D/'config-parse-observations.json'))==2
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md'}
changed=subprocess.check_output(['git','diff','--name-only'],cwd=R,text=True).splitlines();assert set(changed)==allowed,changed
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--check'],cwd=R,check=True)
pages=list((R/'docs/zh-cn').rglob('*.md'));assert len(pages)==348,len(pages)
extra=[R/'research/manifests/hunyuan-video-primary-v1.json',R/'research/hunyuan-video-primary-acceptance-v1.json']+list((R/'research/reading').glob('hunyuan-video*-v1.*'))
scanned=[p for p in D.rglob('*') if p.is_file()]+[R/n for n in allowed]+extra
patterns=[re.compile(rb'(?:Sign'+rb'ature|Policy|X-Amz-Credential|X-Amz-Signature)=[A-Za-z0-9%_-]{10,}'),re.compile(rb'\b(?:sk|hf)-[A-Za-z0-9]{25,}'),re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
for p in scanned:
    assert p.suffix not in ['.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'],p
    assert not any(r.search(p.read_bytes()) for r in patterns),p
statuses={p.name:read(p)['exit_code'] for p in D.glob('*.status.json')};assert statuses.get('delivery-v1.status.json')==1;assert all(v==0 for k,v in statuses.items() if k!='delivery-v1.status.json')
assert read(D/'finalize-v1.status.json')['exit_code']==0
out={'passed':True,'cache_hashes':len(read(D/'cache-file-index.json')),'source_lock_files':len(read(D/'final-draft-source-lock.json')),'maintenance_changes_reversible_or_surgical':True,'dedup_equal_ranges_verified':True,'dedup_target_coverage_complete':True,'two_expected_non_strict_upstream_labels_preserved':True,'formal_content':341,'navigation':7,'formal_markdown_files':348,'tracked_changes_exactly_four_maintenance_files':True,'current_authored_whitespace_passed':True,'files_scanned_for_transient_signatures_and_key_patterns':len(scanned),'statuses_terminal_with_preserved_initial_EOF_failure':statuses,'whole_book_acceptance':False}
with (D/'delivery-check.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(out)
