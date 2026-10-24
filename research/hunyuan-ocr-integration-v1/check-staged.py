from pathlib import Path
import ast,json,hashlib,subprocess,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;prefix='research/hunyuan-ocr-integration-v1/'
def git(*args):return subprocess.check_output(['git',*args],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-ocr-integration-acceptance-v1.json','research/manifests/hunyuan-ocr-integration-v1.json','research/reading/hunyuan-ocr-integration-v1.md','research/reading/hunyuan-ocr-integration-files-v1.jsonl'}
live={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
paths={x.decode('utf8') for x in git('diff','--cached','--name-only','-z').split(b'\0') if x};assert paths and all(p in allowed or p.startswith(prefix) for p in paths)
assert not git('diff','--name-only','-z')
untracked={x.decode('utf8') for x in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if x};assert untracked<=live,untracked
index={}
for row in git('ls-files','-s','-z').split(b'\0'):
    if row:
        meta,path=row.split(b'\t',1);index[path.decode('utf8')]=meta.decode().split()
records=[];links=[]
for path in sorted(paths-live):
    p=R/path;b=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0'
    assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==blob,path
    assert p.suffix not in {'.pt','.pth','.safetensors','.bin','.png','.jpg','.pdf','.zip'}
    assert not any(x in path for x in ['.references/','node_modules/','.venv/'])
    if '/before/' not in path:assert not any(x in b for x in [b'-----BEGIN '+b'PRIVATE KEY-----',b'github'+b'_pat_',b'ghp'+b'_',b'q-signature'+b'=']),path
    if p.suffix=='.py':ast.parse(b.decode('utf8'))
    if p.suffix=='.json':json.loads(b)
    if p.suffix=='.jsonl':
        for line in b.decode('utf8').splitlines():json.loads(line)
    if p.suffix=='.md' and '/before/' not in path and (path.startswith(prefix) or path=='research/reading/hunyuan-ocr-integration-v1.md'):
        for target in re.findall(r'\]\(([^)]+)\)',b.decode('utf8')):
            if not target.startswith(('https:','http:','#')):
                assert (p.parent/target.split('#')[0]).exists(),target;links.append({'from':path,'target':target})
    records.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
lock=json.loads((D/'final-draft-source-lock.json').read_bytes());assert len(lock)==17
for row in lock:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
assert not git('diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json')
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'parent_commit':git('rev-parse','HEAD').decode().strip(),'files_verified':len(records),'files':records,'all_staged_blobs_equal_disk':True,'draft_source_lock_files':17,'relative_links':links,'raw_whitespace_exclusions':['before snapshots','raw logs'],'all_other_untracked_are_live_proof_outputs':True,'live_outputs':sorted(live),'docs_labs_tests_dependencies_unchanged':True,'upstream_snapshots_weights_credentials_staged':False}
with (D/'staged-proof.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(records),'relative_links':len(links),'lock':17})
