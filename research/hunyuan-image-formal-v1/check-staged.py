from pathlib import Path
import json,subprocess,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
names=[x.decode('utf8') for x in subprocess.check_output(['git','diff','--cached','--name-only','-z'],cwd=R).split(b'\0') if x]
assert names and all(not x.startswith(('.references/','.venv','node_modules/')) and not x.endswith(('.pt','.pth')) for x in names)
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R),'unstaged tracked changes'
q=subprocess.run(['git','cat-file','--batch'],input=''.join(':'+x+'\n' for x in names).encode(),stdout=subprocess.PIPE,cwd=R,check=True).stdout;offset=0;rows=[]
for name in names:
    end=q.index(b'\n',offset);header=q[offset:end].split();size=int(header[-1]);offset=end+1;content=q[offset:offset+size];offset+=size+1;assert content==(R/name).read_bytes(),name;rows.append({'path':name,'bytes':size,'sha256':hashlib.sha256(content).hexdigest()})
assert offset==len(q)
subprocess.run(['git','-c','core.whitespace=cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/hunyuan-image-formal-v1/before/**',':(exclude)research/hunyuan-image-formal-v1/*.log'],cwd=R,check=True)
out={'passed':True,'files':len(rows),'bytes':sum(x['bytes'] for x in rows),'staged_equals_worktree':True,'no_upstream_dependencies_tensors':True,'rows':rows};target=R/'tmp/hunyuan-image-formal-v1/staged-check.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:v for k,v in out.items() if k!='rows'})
