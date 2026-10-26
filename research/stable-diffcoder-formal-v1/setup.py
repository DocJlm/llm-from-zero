from pathlib import Path
import json,shutil,subprocess,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()=='6c9ed9027310c42d897058c18eb82f77c566af30'
assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=R).strip()
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json','docs/zh-cn/models/seed-code.md','docs/zh-cn/papers/seed-diffusion.md','docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md','docs/.vitepress/theme/index.js']:
    dst=D/'before'/rel;dst.parent.mkdir(parents=True,exist_ok=True);assert not dst.exists();shutil.copyfile(R/rel,dst)
shutil.copyfile(R/'research/stable-diffcoder-primary-v1/run-command.py',D/'run-command.py')
files=[]
for folder in ['labs/52-diffusion-language','labs/34-data-pipeline/seed-code-companion-v1']:
    for p in sorted((R/folder).rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts:
            b=p.read_bytes();files.append({'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(D/'old-lab-lock.json').write_text(json.dumps({'files':files},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
(D/'start.json').write_text(json.dumps({'parent_commit':'6c9ed9027310c42d897058c18eb82f77c566af30','previous_turn':'progress','goal':'active','new_full_reading_credit':0,'formal_before':380,'navigation':7,'scope':'Stable paper page, model increment, original standard-library companion and two interactive illustrations'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print('before files and old labs locked',len(files))
