"""Check staged scope and retain byte-exact historical evidence whitespace."""
from pathlib import Path
import json,re,subprocess,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
BASE='ef1c398778e3f0ea7f9a1d35c6fdecbe29e547bc'
cmd=['git','-c','core.whitespace=trailing-space,space-before-tab,cr-at-eol','diff','--cached','--check']
p=subprocess.run(cmd,cwd=R,capture_output=True)
lines=p.stdout.decode('utf-8').splitlines();issues=[]
for line in lines:
    m=re.match(r'^(.*?):(\d+): (.*)$',line)
    if not m:continue
    path,num,kind=m.groups()
    assert path.startswith('research/stable-diffcoder-primary-v1/before/'),(path,num,kind)
    original=path.split('/before/',1)[1]
    b=(R/path).read_bytes();prior=subprocess.check_output(['git','show',BASE+':'+original],cwd=R)
    assert b==prior
    issues.append({'path':path,'line':int(num),'kind':kind,'reason':'byte-exact pre-existing maintenance snapshot'})
assert p.returncode==0 or issues
names=subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R,text=True).splitlines()
assert not any(n.startswith(('.references/','docs/','labs/')) for n in names)
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
obj={'staged_files_checked':len(names),'git_whitespace_exit':p.returncode,'windows_CR_at_EOL_treated_as_line_ending':True,'new_content_whitespace_errors':0,'preserved_history_exceptions':issues,'upstream_snapshots_staged':False,'formal_pages_or_labs_modified':False}
with (D/'staged-check.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(obj,ensure_ascii=False,indent=2))
