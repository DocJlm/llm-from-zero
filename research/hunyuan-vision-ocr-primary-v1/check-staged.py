from pathlib import Path
import json,hashlib,subprocess,ast,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;prefix='research/hunyuan-vision-ocr-primary-v1/'
def run(*args):return subprocess.check_output(['git',*args],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/hunyuan-vision-ocr-primary-acceptance-v1.json','research/manifests/hunyuan-vision-ocr-primary-v1.json','research/reading/hunyuan-vision-ocr-primary-v1.md','research/reading/hunyuan-vision-ocr-files-v1.jsonl','research/reading/hunyuan-ocr10-pages-v1.jsonl','research/reading/hunyuan-ocr15-pages-v1.jsonl'}
live={prefix+x for x in ['staged-proof.json','staged-v1.log','staged-v1.status.json']}
paths={x.decode('utf8') for x in run('diff','--cached','--name-only','-z').split(b'\0') if x};assert paths and all(p in allowed or p.startswith(prefix) for p in paths)
assert not run('diff','--name-only','-z'),'Unstaged tracked changes'
untracked={x.decode('utf8') for x in run('ls-files','--others','--exclude-standard','-z').split(b'\0') if x};assert untracked<=live,untracked
index={}
for r in run('ls-files','-s','-z').split(b'\0'):
    if r:
        meta,path=r.split(b'\t',1);mode,blob,stage=meta.decode().split();index[path.decode('utf8')]=(mode,blob,stage)
rows=[];md_links=[]
for path in sorted(paths-live):
    p=R/path;b=p.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0'
    assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==blob,path
    assert p.suffix not in {'.pt','.pth','.safetensors','.bin','.png','.jpg','.pdf','.zip'},path
    assert not any(s in path for s in ['.references/','node_modules/','.venv/']),path
    if '/before/' not in path:
        assert not any(s in b for s in [b'-----BEGIN '+b'PRIVATE KEY-----',b'github'+b'_pat_',b'ghp'+b'_',b'q-signature'+b'=']),path
        if p.suffix in {'.json','.jsonl','.log','.md'}:assert b'poc_token'+b'=' not in b,path
    if p.suffix=='.py':ast.parse(b.decode('utf8'))
    if p.suffix=='.json':json.loads(b)
    if p.suffix=='.jsonl':
        for line in b.decode('utf8').splitlines():json.loads(line)
    if p.suffix=='.md' and path in {'research/reading/hunyuan-vision-ocr-primary-v1.md',prefix+'adoption-next.md',prefix+'teaching-adoption.md'}:
        for target in re.findall(r'\]\(([^)]+)\)',b.decode('utf8')):
            if not target.startswith(('http:','https:','#')):
                assert (p.parent/target.split('#')[0]).exists(),(path,target);md_links.append({'source':path,'target':target})
    rows.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
lock=json.loads((D/'final-draft-source-lock.json').read_bytes());assert len(lock)==10
for x in lock:assert hashlib.sha256((R/x['path']).read_bytes()).hexdigest()==x['sha256']
assert not run('diff','HEAD','--name-only','--','docs','labs','tests','package.json','package-lock.json')
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'parent_commit':run('rev-parse','HEAD').decode().strip(),'files_verified':len(rows),'files':rows,'staged_blobs_equal_disk':True,'new_draft_lock':len(lock),'relative_links':md_links,'raw_whitespace_exclusions':['before snapshots','raw logs'],'all_other_untracked_are_live_proof_outputs':True,'live_outputs':sorted(live),'docs_labs_tests_dependencies_unchanged':True,'upstream_snapshots_weights_credentials_staged':False}
with (D/'staged-proof.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'files_verified':len(rows),'relative_links':len(md_links),'lock_files':len(lock)})
