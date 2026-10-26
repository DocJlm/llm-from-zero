from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
base=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert base=='d42fc06fac51448686e9a4a9aceeab959ee9d8fd'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
paths=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'docs/.vitepress/theme/index.js','docs/zh-cn/models/seed-code.md','docs/zh-cn/papers/stable-diffcoder.md',
 'docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md','docs/zh-cn/course/13-inference-deployment/kv-cache.md']
for rel in paths:
    dst=D/'before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(R/rel,dst)
shutil.copyfile(R/'research/stable-diffcoder-formal-v1/run-command.py',D/'run-command.py')
rows=[]
for folder in ['labs/52-diffusion-language','labs/34-data-pipeline/seed-code-companion-v1']:
    for p in sorted((R/folder).rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            b=p.read_bytes();rows.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
for name,value in [('old-lab-lock.json',{'files':rows}),('start.json',{'parent_commit':base,'previous_turn':'progress',
 'goal':'active','formal_before':381,'navigation':7,'new_reading_credit':0,'scope':'Cola model and paper formal pages, two Vue interactions, canonical companion download and local site acceptance'})]:
    with (D/name).open('x',encoding='utf-8',newline='\n') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
print('Preserved files and locked lab bytes:',len(rows))
