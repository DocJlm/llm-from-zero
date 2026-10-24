from pathlib import Path
import ast,json,hashlib,subprocess,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;prefix='research/faithful-cells-core-v1/';lab='labs/150-faithful-cells/'
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
allowed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/faithful-cells-core-acceptance-v1.json','research/manifests/faithful-cells-core-v1.json','research/reading/faithful-cells-core-v1.md'}
live={prefix+n for n in ['staged-proof-v2.json','staged-v2.log','staged-v2.status.json']}
paths={p.decode() for p in git('diff','--cached','--name-only','-z').split(b'\0') if p};assert all(p in allowed or p.startswith((prefix,lab)) for p in paths)
assert not git('diff','--name-only','-z')
untracked={p.decode() for p in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p};assert untracked<=live,untracked
index={}
for line in git('ls-files','-s','-z').split(b'\0'):
    if line:
        meta,name=line.split(b'\t',1);index[name.decode()]=meta.decode().split()
records=[];links=[];images=0
for path in sorted(paths-live):
    f=R/path;b=f.read_bytes();mode,blob,stage=index[path];assert mode=='100644' and stage=='0'
    assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==blob,path
    assert f.suffix not in ['.pt','.pth','.safetensors','.pdf','.bin']
    assert not any(x in path for x in ['.references/','node_modules/','.venv/'])
    if f.suffix=='.png':assert path.startswith(lab+'data-v1/');images+=1
    elif f.suffix=='.zip':assert path==prefix+'faithful-cells-core-v1.zip'
    else:
        if '/before/' not in path:assert not any(x in b for x in [b'-----BEGIN '+b'PRIVATE KEY-----',b'github'+b'_pat_',b'ghp'+b'_',b'q-signature'+b'=']),path
        if f.suffix=='.py':ast.parse(b.decode('utf8'))
        if f.suffix=='.json':json.loads(b)
        if f.suffix=='.jsonl':
            for line in b.decode('utf8').splitlines():json.loads(line)
        if f.suffix=='.md' and '/before/' not in path and '/source-' not in path and not path.endswith('adopted-design-v2.md') and (path.startswith((prefix,lab)) or path=='research/reading/faithful-cells-core-v1.md'):
            for target in re.findall(r'\]\(([^)]+)\)',b.decode('utf8')):
                if not target.startswith(('http:','https:','#')):assert (f.parent/target.split('#')[0]).exists(),target;links.append({'from':path,'target':target})
    records.append({'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':blob})
lab_index=json.loads((D/'lab-file-index.json').read_bytes());assert len(lab_index)==3891 and {p for p in paths if p.startswith(lab)}=={r['path'] for r in lab_index}
locks=json.loads((D/'final-draft-source-lock.json').read_bytes());assert len(locks)==11
for row in lab_index+locks:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
assert images==3858
check=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':!'+prefix+'before/**',':!'+prefix+'*.log'],cwd=R,capture_output=True,text=True,encoding='utf8');assert check.returncode==0,check.stdout+check.stderr
result={'passed':True,'parent_commit':git('rev-parse','HEAD').decode().strip(),'files_verified':len(records),'files':records,'all_staged_blobs_equal_disk':True,'new_lab_files':3891,'original_PNG_files':images,'research_source_lock_files':11,'relative_links':links,'raw_whitespace_exclusions':['before snapshots','raw logs'],'historical_link_check_exclusions':['source snapshots','adopted design snapshot'],'live_outputs':sorted(live),'upstream_snapshots_weights_credentials_staged':False}
with (D/'staged-proof-v2.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'staged_files':len(records),'Lab_files':3891,'PNGs':images,'links':len(links),'locks':11})
