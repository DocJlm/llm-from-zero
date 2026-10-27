from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;BASE='49ffe5cd0eb97ca66a21cd5e7debe5785b35ac94'
def git(*a):return subprocess.check_output(['git',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==BASE and not git('diff','HEAD','--name-only').strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
paths += [p.relative_to(R).as_posix() for p in sorted((R/'docs/.vitepress/theme').rglob('*')) if p.is_file() and p.suffix in ['.css','.vue','.js','.mjs']]
for rel in paths:
    p=D/'before'/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write((R/rel).read_bytes())
protected=[]
for base in ['docs/zh-cn','labs']:
    raw=git('ls-files','-s','-z','--',base)
    with (D/(base.replace('/','-')+'-index.bin')).open('xb') as f:f.write(raw)
    protected.append({'root':base,'records':len(raw.split(b'\0'))-1})
with (D/'start.json').open('x',encoding='utf8') as f:json.dump({'parent_commit':BASE,'previous_goal_turn':'progress','goal_status':'active','formal_content':405,'navigation':7,'scope':'shared table cell inheritance and old table font responsiveness audit; no learning content or lab result changes','protected_indexes':protected,'before_files':len(paths),'new_reading_credit':0,'new_agents':0},f,ensure_ascii=False,indent=2);f.write('\n')
for name in ['run-command.py','pw.py','pw-run.py','browser-runtime-start.js']:
    text=(R/'research/seed-audio-formal-v1'/name).read_text('utf8').replace('seed-audio-formal-v1','table-reader-font-v1').replace('seedaudio','tablefont').replace('seedAudio','tableFont')
    with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(text)
print(json.dumps({'before_files':len(paths),'protected':protected}))
