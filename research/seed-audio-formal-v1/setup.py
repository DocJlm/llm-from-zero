from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='29df40cd8b5b181d0f8c4af1fa11be646bac8813'
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE and not git('diff','HEAD','--name-only').strip()
roots=['labs/105-speech-recognition','labs/106-speech-generation','labs/143-reference-voice','labs/153-beat-preservation']
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/zh-cn/models/seed-video.md',
 'docs/zh-cn/course/16-multimodal/speech-recognition.md','docs/zh-cn/course/16-multimodal/speech-generation-dialogue.md',
 'docs/zh-cn/labs/reference-voice.md','docs/zh-cn/labs/beat-preservation.md']+[p+'/README.md' for p in roots]
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
with (D/'old-lab-index.bin').open('xb') as f:f.write(git('ls-files','-s','-z','--',*roots))
rows=[]
for root in roots:
    for p in sorted((R/root).iterdir()):
        if p.is_file():
            b=p.read_bytes();rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
for name,obj in [('lab-root-preservation.json',rows),('start.json',{'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active','formal_before':398,'navigation':7,'new_reading_credit':0,'new_agents':0,'scope':'seven formal pages, three focused interactions, independent CPU companion, full incremental speech experiment design','preservation_scope':'old tracked Lab105/106/143/153 paths via Git index; root files SHA; no ignored weights modified'})]:
    with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
with (D/'run-command.py').open('xb') as f:f.write((R/'research/seed-audio-primary-v1/run-command.py').read_bytes())
print(json.dumps({'before_files':len(paths),'old_lab_root_files_hashed':len(rows)}))
