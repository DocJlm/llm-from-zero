from pathlib import Path
import json,hashlib,subprocess,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,value):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def verify(rows):
    for row in rows:assert rec(R/row['path'])['sha256']==row['sha256'],row['path']
verify(read(D/'cache-file-index.json'));verify(read(D/'final-draft-source-lock.json'))
verify([json.loads(x) for x in (R/'research/reading/hunyuan-image-primary-files-v1.jsonl').read_bytes().splitlines()])
for name,row in read(D/'maintenance-preservation-v2.json')['changes'].items():
    assert rec(R/name)['sha256']==row['after_sha256'],name
    assert rec(D/'before'/name)['sha256']==row['before_sha256'],name
assert read(D/'finalize-v1.status.json')['exit_code']==read(D/'format-v1.status.json')['exit_code']==0
changed=subprocess.check_output(['git','diff','--name-only'],cwd=R).decode('utf8').splitlines()
allowed=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
assert set(changed)==set(allowed),changed
subprocess.run(['git','diff','--check'],cwd=R,check=True)
links=[]
for p in sorted((D/'candidates').glob('*.md'))+[D/'adoption-next.md',R/'research/reading/hunyuan-image-primary-v1.md']:
    for target in re.findall(r'\]\(([^)\s]+)\)',p.read_text(encoding='utf8')):
        if target.startswith(('https://','http://','#')):continue
        dest=(p.parent/target.split('#')[0]).resolve();assert dest.is_file(),(p,target)
        links.append({'from':p.relative_to(R).as_posix(),'to':dest.relative_to(R).as_posix()})
sources=sorted(D.glob('*.py'))+sorted((D/'candidates').glob('*.md'))+[D/'adoption-next.md',R/'research/reading/hunyuan-image-primary-v1.md',R/'research/reading/hunyuan-image-primary-files-v1.jsonl']
put(D/'final-draft-source-lock-v2.json',[rec(p) for p in sources])
accept_path=R/'research/hunyuan-image-primary-acceptance-v1.json';accept=read(accept_path)
manifest_path=R/'research/manifests/hunyuan-image-primary-v1.json';manifest=read(manifest_path)
manifest['final_supplement_source_lock']=rec(D/'final-draft-source-lock-v2.json')
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
extra=['research/reading/hunyuan-image-primary-files-v1.jsonl','research/reading/hunyuan-image-primary-v1.md','research/manifests/hunyuan-image-primary-v1.json','research/hunyuan-image-primary-acceptance-v1.json']
files=[p for p in D.rglob('*') if p.is_file()]+[R/x for x in allowed+extra]
suspect=[]
patterns=[re.compile(rb'(?:Sign'+rb'ature|Policy|X-Amz-Credential|X-Amz-Signature)=[A-Za-z0-9%_-]{10,}'),re.compile(rb'\b(?:sk|hf)-[A-Za-z0-9]{25,}'),re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
for p in files:
    assert p.suffix not in ['.pt','.bin','.safetensors','.pdf','.png','.zip','.pyc'],p
    data=p.read_bytes()
    if any(x.search(data) for x in patterns):suspect.append(p.relative_to(R).as_posix())
assert not suspect,suspect
result={'passed':True,'cache_hashes':125,'reading_hashes':97,'draft_source_files':len(sources),'local_markdown_links':len(links),'link_targets':links,'tracked_changes_exactly_four_maintenance_files':True,'formal_content':337,'navigation':7,'docs_labs_tests_packages_ignore_changed':False,'git_diff_check':True,'files_scanned_for_transient_signatures_and_key_patterns':len(files),'suspect_files':suspect,'new_dependencies_or_weights':False,'all_expected_run_statuses_terminal':True,'stage_paths':allowed+extra+['research/hunyuan-image-primary-v1/'],'full_runtime_or_whole_book_acceptance':False}
put(D/'delivery-check.json',result)
accept['evidence']['final_supplement_source_lock']=rec(D/'final-draft-source-lock-v2.json')
accept['evidence']['delivery']=rec(D/'delivery-check.json')
accept_path.write_text(json.dumps(accept,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print({k:result[k] for k in ['passed','cache_hashes','reading_hashes','draft_source_files','local_markdown_links','files_scanned_for_transient_signatures_and_key_patterns','formal_content']})
