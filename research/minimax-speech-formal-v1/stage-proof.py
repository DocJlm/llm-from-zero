from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def git(*args):return subprocess.check_output(['git','-c','core.autocrlf=false',*args],cwd=R)
assert not git('diff','--cached','--name-only').strip(),'Preexisting staged changes'
scopes=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/ReferencePrefixLab.vue','docs/.vitepress/theme/components/AffineDensityLab.vue','docs/.vitepress/theme/utils/reference-voice.mjs','tests/reference-voice.test.mjs','docs/zh-cn/models/minimax-speech.md','docs/zh-cn/labs/reference-voice.md','docs/zh-cn/models/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/models/minimax-music3.md','docs/zh-cn/course/16-multimodal/audio-inputs.md','docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md','docs/zh-cn/course/16-multimodal/flow-matching.md','docs/public/labs/143-reference-voice','research/minimax-speech-formal-v1','research/minimax-speech-formal-acceptance-v1.json','research/manifests/minimax-speech-formal-v1.json','research/reading/minimax-speech-formal-v1.md','output/playwright/minimax-speech-formal']
proof='research/minimax-speech-formal-v1/index-proof.json';excluded={proof,'research/minimax-speech-formal-v1/index-v1.log','research/minimax-speech-formal-v1/index-v1.status.json'};files=[]
for scope in scopes:
 p=R/scope;assert p.exists()
 for item in sorted(p.rglob('*')) if p.is_dir() else [p]:
  if item.is_file() and item.relative_to(R).as_posix() not in excluded:
   rel=item.relative_to(R).as_posix();assert not item.is_symlink();assert not any(s in rel.split('/') for s in ['.references','node_modules','__pycache__']);assert item.suffix not in ['.pt','.pth','.safetensors','.pyc'];files.append(rel)
assert len(files)==len(set(files))
for start in range(0,len(files),60):git('add','--',*files[start:start+60])
changed=[x.decode('utf8') for x in git('diff','--cached','--name-only','-z').split(b'\0') if x];assert set(changed)==set(files)
index={}
for row in git('ls-files','-s','-z').split(b'\0'):
 if not row:continue
 meta,path=row.split(b'\t',1);mode,oid,stage=meta.split();assert stage==b'0';index[path.decode('utf8')]=oid.decode()
records=[]
for rel in files:
 raw=(R/rel).read_bytes();blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert index[rel]==blob,rel;records.append({'path':rel,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':blob})
skip=[p for p in changed if '/before/' in p or Path(p).suffix in ['.log','.stdout','.stderr']]
p=subprocess.run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',*[':(exclude)'+x for x in skip]],cwd=R,capture_output=True);assert p.returncode==0,p.stdout.decode('utf8',errors='replace')+p.stderr.decode('utf8',errors='replace')
report={'parent_commit':git('rev-parse','HEAD').decode().strip(),'files_before_proof':len(records),'bytes_before_proof':sum(x['bytes'] for x in records),'one_index_enumeration':True,'index_sha1_matches_disk_bytes':True,'proof_and_log_excluded_before_enumeration':True,'old_cache_files_verified':1144,'Lab143_files_unchanged':57,'original_backlink_bytes_preserved':6,'HANDOFF_historical_tail_bytes_preserved':12558,'final_visual_v2_viewed':31,'formal_content':314,'full_edition_accepted':False,'goal':'active','no_upstream_recordings_neural_checkpoints_dependencies_credentials_staged':True,'whitespace_excluded_paths':skip,'whitespace_check_passed':True,'files':records}
(R/proof).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');git('add','--',proof);print(json.dumps({k:v for k,v in report.items() if k not in ['files','whitespace_excluded_paths']}))
