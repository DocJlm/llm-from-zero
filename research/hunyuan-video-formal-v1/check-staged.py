from pathlib import Path
import hashlib,io,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
start=json.loads((D/'start.json').read_bytes());assert git('rev-parse','HEAD').decode().strip()==start['parent_commit']
names=git('diff','--cached','--name-only','-z').decode().strip('\0').split('\0')
fixed={'HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','research/reading/hunyuan-video-formal-v1.md','research/manifests/hunyuan-video-formal-v1.json','research/hunyuan-video-formal-acceptance-v1.json','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/utils/video-conditions.mjs','docs/.vitepress/theme/components/VideoConditionLab.vue','docs/.vitepress/theme/components/VideoSparseBlocksLab.vue','tests/video-conditions.test.mjs'}
fixed|={'docs/zh-cn/'+p for p in start['backlink_files']}
fixed|={'docs/zh-cn/'+p for p in json.loads((D/'integration.json').read_bytes())['pages']}
stream=io.BytesIO(subprocess.run(['git','cat-file','--batch'],cwd=R,input=''.join(':'+n+'\n' for n in names).encode(),stdout=subprocess.PIPE,check=True).stdout)
rows=[]
patterns=[re.compile(rb'\b(?:sk|hf)-[A-Za-z0-9]{25,}'),re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),re.compile(rb'(?:Sign'+rb'ature|Policy|X-Amz-Credential|X-Amz-Signature)=[A-Za-z0-9%_-]{10,}')]
for name in names:
    assert name in fixed or name.startswith(('research/hunyuan-video-formal-v1/','docs/public/labs/152-turning-boat/')),name
    header=stream.readline().decode().split();assert header[1]=='blob';raw=stream.read(int(header[2]));assert stream.read(1)==b'\n'
    assert raw==(R/name).read_bytes(),name
    assert '.pt' not in Path(name).name and Path(name).suffix in ['.md','.json','.jsonl','.py','.mjs','.js','.vue','.png','.zip','.txt','.log'],name
    if Path(name).suffix not in ['.png','.zip']:assert not any(p.search(raw) for p in patterns),name
    rows.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
assert not stream.read() and not git('diff','--name-only')
for row in json.loads((D/'final-source-lock.json').read_bytes()):
    assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256']
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/hunyuan-video-formal-v1/before/**',':(exclude)research/hunyuan-video-formal-v1/*.log',':(exclude)docs/public/labs/152-turning-boat/*.txt'],cwd=R,check=True)
report={'passed':True,'checked_files':len(rows),'checked_bytes':sum(x['bytes'] for x in rows),'only_intended_paths_staged':True,'index_equals_worktree':True,'source_locks_checked':True,'files':rows}
with (D/'staged-check.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print({k:v for k,v in report.items() if k!='files'})
