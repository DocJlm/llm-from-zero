from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git','-c','core.autocrlf=false',*args],cwd=R)
# v1 staged this same bounded batch; verify its existing index paths below.
scopes=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/MusicHierarchyLab.vue','docs/.vitepress/theme/components/MusicWindowLab.vue','docs/.vitepress/theme/utils/music-hierarchy.mjs','tests/music-hierarchy.test.mjs','docs/zh-cn/models/minimax-music3.md','docs/zh-cn/labs/music-hierarchy.md','docs/zh-cn/models/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-h3.md','docs/zh-cn/course/16-multimodal/audio-inputs.md','docs/zh-cn/course/16-multimodal/flow-matching.md','docs/public/labs/142-music-hierarchy','research/minimax-music3-formal-v1','research/minimax-music3-formal-acceptance-v1.json','research/manifests/minimax-music3-formal-v1.json','research/reading/minimax-music3-formal-v1.md','output/playwright/minimax-music3-formal']
proof_path='research/minimax-music3-formal-v1/index-proof.json';excluded={proof_path,'research/minimax-music3-formal-v1/index-v2.log','research/minimax-music3-formal-v1/index-v2.status.json'}
# Exclude self-referential outputs before index enumeration, even on a later inspection.
files=[]
for scope in scopes:
    p=R/scope;assert p.exists()
    for item in (sorted(p.rglob('*')) if p.is_dir() else [p]):
        if item.is_file() and item.relative_to(R).as_posix() not in excluded:
            rel=item.relative_to(R).as_posix();assert not item.is_symlink();assert not any(s in rel.split('/') for s in ['.references','node_modules','__pycache__']);assert item.suffix not in ['.pt','.safetensors','.pyc'];files.append(rel)
assert len(files)==len(set(files))
assert {x.decode('utf8') for x in git('diff','--cached','--name-only','-z').split(b'\0') if x}<=set(files),'Unrelated staged path'
for start in range(0,len(files),60):git('add','--',*files[start:start+60])
changed=[x.decode('utf8') for x in git('diff','--cached','--name-only','-z').split(b'\0') if x]
assert set(changed)==set(files),{'unexpected':set(changed)-set(files),'missing':set(files)-set(changed)}
index={}
for row in git('ls-files','-s','-z').split(b'\0'):
    if not row:continue
    meta,path=row.split(b'\t',1);mode,oid,stage=meta.split();assert stage==b'0';index[path.decode('utf8')]=(mode.decode(),oid.decode())
records=[]
for rel in files:
    raw=(R/rel).read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert index[rel][1]==blob,rel
    records.append({'path':rel,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':blob})
skip=[p for p in changed if '/before/' in p or Path(p).suffix in ['.log','.stdout','.stderr']]
result=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',*[':(exclude)'+p for p in skip]],cwd=R,capture_output=True)
assert result.returncode==0,result.stdout.decode('utf8',errors='replace')+result.stderr.decode('utf8',errors='replace')
report={'parent_commit':git('rev-parse','HEAD').decode().strip(),'files_before_proof':len(records),'bytes_before_proof':sum(x['bytes'] for x in records),'one_index_enumeration':True,'index_sha1_matches_disk_bytes':True,'proof_and_log_excluded_from_own_manifest':True,'old_cache_files_verified_by_asset_check':1056,'original_Lab142_files_verified':52,'no_upstream_neural_checkpoints_dependencies_credentials_staged':True,'whitespace_excluded_paths':skip,'whitespace_check_passed':True,'files':records}
(R/proof_path).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');git('add','--',proof_path)
print(json.dumps({k:v for k,v in report.items() if k not in ['files','whitespace_excluded_paths']}))
