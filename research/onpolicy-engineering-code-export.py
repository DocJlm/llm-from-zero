"""Export only selected fixed official source blobs, without import/execution."""
from pathlib import Path
import hashlib
import json
import subprocess
import ast

ROOT=Path(__file__).resolve().parents[1]
GIT=ROOT/'.references/onpolicy-engineering/cookbook-git'
COMMIT='1e53aa3d1cdd6389b3290c2574641eccc0503242'
assert subprocess.check_output(['git','-C',str(GIT),'rev-parse','HEAD'],text=True).strip()==COMMIT
names=[
 'tinker_cookbook/recipes/distillation/README.md',
 'tinker_cookbook/recipes/distillation/off_policy_reasoning.py',
 'tinker_cookbook/recipes/distillation/on_policy_distillation.py',
 'tinker_cookbook/recipes/distillation/on_policy_multi_teacher.py',
 'tinker_cookbook/distillation/train_on_policy.py',
 'tinker_cookbook/distillation/train_off_policy.py',
 'tinker_cookbook/distillation/datasets.py',
 'tinker_cookbook/rl/data_processing.py',
 'tinker_cookbook/rl/train.py',
 'tinker_cookbook/completers.py',
 'tinker_cookbook/recipes/distillation/harbor_multiturn.py',
 'tinker_cookbook/recipes/distillation/on_policy_distillation_harbor_multi_turn.py',
]
files=[]
for name in names:
    data=subprocess.check_output(['git','-C',str(GIT),'show',f'{COMMIT}:{name}'])
    blob=subprocess.check_output(['git','-C',str(GIT),'rev-parse',f'{COMMIT}:{name}'],text=True).strip()
    assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==blob
    p=ROOT/'.references/onpolicy-engineering/cookbook-source'/COMMIT/name
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data)
    item={'repo_path':name,'path':p.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
          'git_blob_sha1':blob,'lines':len(data.decode().splitlines()),'status':'acquired_not_yet_read'}
    if p.suffix=='.py':
        item['definitions']=[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in ast.walk(ast.parse(data.decode())) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
    files.append(item)
out=ROOT/'research/manifests/onpolicy-engineering-code-acquisition.json'
with out.open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'schema':'onpolicy-cookbook-acquisition-v1','repo':'https://github.com/thinking-machines-lab/tinker-cookbook',
      'commit':COMMIT,'commit_date':'2026-09-18T18:26:46-07:00','acquisition':'shallow blob-filtered no-checkout git clone; export only these12 blobs with git show; no code run',
      'files':files},f,ensure_ascii=False,indent=2)
    f.write('\n')
print(json.dumps([{'file':x['repo_path'],'lines':x['lines']} for x in files],ensure_ascii=False))
