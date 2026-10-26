"""Verify immutable local evidence and stage this batch's explicit scope."""
from pathlib import Path
import ast,datetime,hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;N=D.name
BASE='29df40cd8b5b181d0f8c4af1fa11be646bac8813'
OWNED=['HANDOFF.md', 'research/first-edition-remaining-20261021.md', 'research/implementation-log.md', 'research/model-source-inbox.json', 'docs/.vitepress/theme/index.js', 'docs/.vitepress/theme/data/catalog.json', 'docs/.vitepress/theme/components/ContextSpeechLab.vue', 'docs/.vitepress/theme/components/InterpretationCommitLab.vue', 'docs/.vitepress/theme/components/SpeechRewardLab.vue', 'docs/.vitepress/theme/components/seed-audio-lab.css', 'docs/.vitepress/theme/utils/seed-audio.mjs', 'tests/seed-audio.test.mjs', 'docs/zh-cn/models/seed-audio.md', 'docs/zh-cn/papers/seed-tts.md', 'docs/zh-cn/papers/seed-asr.md', 'docs/zh-cn/papers/clasi.md', 'docs/zh-cn/papers/seed-liveinterpret.md', 'docs/zh-cn/papers/seed-full-duplex.md', 'docs/zh-cn/papers/seed-scene-audio.md', 'docs/zh-cn/models/seed-video.md', 'docs/zh-cn/course/16-multimodal/speech-recognition.md', 'docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md', 'docs/zh-cn/labs/reference-voice.md', 'docs/zh-cn/labs/beat-preservation.md', 'labs/105-speech-recognition/README.md', 'labs/106-speech-generation/README.md', 'labs/143-reference-voice/README.md', 'labs/153-beat-preservation/README.md', 'labs/106-speech-generation/seed-audio-v1/', 'docs/public/labs/seed-audio/', 'output/playwright/seed-audio-formal-v1/', 'research/seed-audio-formal-v1/', 'research/reading/seed-audio-formal-v1.md', 'research/seed-audio-formal-acceptance-v1.json']
REPORT=f'research/{N}/staging-check.json'
def git(*args,check=True):return subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false',*args],cwd=R,capture_output=True,check=check)
def read(p):return json.loads(p.read_bytes())
def identity(row):
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']
def owned(p):return any(p.startswith(q) if q.endswith('/') else p==q for q in OWNED)
def names(raw):return [x.decode('utf8') for x in raw.split(b'\0') if x]
assert git('rev-parse','HEAD').stdout.decode().strip()==BASE
assert not git('diff','--cached','--name-only').stdout.strip()
assert not git('ls-files','.references').stdout.strip()
changed=set(names(git('diff','--name-only','-z').stdout));untracked=set(names(git('ls-files','--others','--exclude-standard','-z').stdout))
assert all(owned(p) for p in changed|untracked), sorted(p for p in changed|untracked if not owned(p))
lock=read(D/'formal-lock.json')
for key in ['files','screenshots','evidence_files']:
    for row in lock[key]:identity(row)
for row in read(D/'maintenance-check.json')['files']:identity(row['file'])
assert read(D/'seal-v1.status.json')['exit_code']==0
assert read(D/'final-evidence.json')['local_functional_acceptance']
assert read(D/'final-evidence.json')['prior_whole_book_hydration_warning_open']
assert len(list((R/'docs/zh-cn').rglob('*.md')))==412
evidence_exceptions=[]
before_count=0
for p in sorted((D/'before').rglob('*')):
    if p.is_file():
        rel=p.relative_to(D/'before').as_posix();assert p.read_bytes()==git('show',f'{BASE}:{rel}').stdout
        evidence_exceptions.append(p.relative_to(R).as_posix());before_count+=1
assert before_count==15
evidence_exceptions += [p.relative_to(R).as_posix() for p in sorted(D.rglob('*.log'))]
for p in list(D.glob('*.py'))+list((R/'labs/106-speech-generation/seed-audio-v1').glob('*.py')):ast.parse(p.read_text('utf8'),filename=str(p))
# Invalid JSON specimens under control-cases are intentional verifier tests, not project metadata.
for p in list(D.glob('*.json'))+list((R/'labs/106-speech-generation/seed-audio-v1').rglob('*.json')):read(p)
env=os.environ.copy();env['HTTPS_PROXY']='http://127.0.0.1:7897'
remote=subprocess.run(['gh','api','repos/DocJlm/llm-from-zero','--jq','{private: .private, has_pages: .has_pages, default_branch: .default_branch}'],cwd=R,env=env,capture_output=True,check=True)
repo=json.loads(remote.stdout);assert repo=={'private':True,'has_pages':False,'default_branch':'main'}
git('add','--',*OWNED)
staged=names(git('diff','--cached','--name-only','-z').stdout)
assert all(owned(p) for p in staged)
assert not any(p.startswith(('.references/','node_modules/','.venv')) or p.endswith(('.pt','.pth','.safetensors','auth.json')) for p in staged)
largest=sorted([{'path':p,'bytes':(R/p).stat().st_size} for p in staged],key=lambda x:x['bytes'],reverse=True)[:10]
assert largest[0]['bytes']<50*1024*1024
args=['-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check']
initial=git(*args,check=False);assert initial.returncode in (0,2)
exceptions=[]
if initial.returncode:
    offending=set(re.findall(r'^([^\r\n]+?):\d+:',initial.stdout.decode('utf8','replace'),re.M))
    assert offending and offending<=set(evidence_exceptions),sorted(offending-set(evidence_exceptions))
    exceptions=sorted(offending)
    final=git(*args,'--','.',*[':(exclude)'+p for p in exceptions],check=False)
    assert final.returncode==0,(final.stdout+final.stderr).decode('utf8','replace')
report={'passed':True,'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'baseline':BASE,'repository':repo,
 'locked_formal_files_verified':len(lock['files']),'screenshot_files_verified':len(lock['screenshots']),'locked_evidence_files_verified':len(lock['evidence_files']),
 'before_copies_equal_committed_originals':before_count,'maintenance_hashes_match':True,'source_python_and_metadata_parse_passed':True,
 'intentionally_invalid_control_case_JSON_not_treated_as_metadata':True,'largest_files':largest,
 'whitespace_full_scope_exit':initial.returncode,'whitespace_full_scope_output':initial.stdout.decode('utf8','replace'),
 'exact_evidence_paths_excluded_from_whitespace_only':exceptions,'all_other_staged_whitespace_passed':True,
 'allowed_paths':OWNED,'staged_paths':sorted(set(staged+[REPORT])),'source_snapshots_staged':False,'public_release':False,'whole_goal_complete':False}
with (R/REPORT).open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
git('add','--',REPORT)
assert not git('diff','--name-only').stdout.strip()
assert not git('ls-files','--others','--exclude-standard').stdout.strip()
assert set(names(git('diff','--cached','--name-only','-z').stdout))==set(report['staged_paths'])
print(json.dumps({'passed':True,'staged_files':len(report['staged_paths']),'repository':repo,'raw_whitespace_exit':initial.returncode,'evidence_exceptions':exceptions},ensure_ascii=False))
