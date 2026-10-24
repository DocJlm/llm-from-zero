from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def rec(p):return {'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size}
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
check=subprocess.run(['git','diff','--check'],cwd=R,capture_output=True,text=True,encoding='utf8')
expected=['research/implementation-log.md:4357: new blank line at EOF.','research/model-source-inbox.json:1557: trailing whitespace.','research/model-source-inbox.json:1558: trailing whitespace.','research/model-source-inbox.json:1613: trailing whitespace.']
assert check.returncode==2 and all(s in check.stdout for s in expected),check.stdout
backups={}
for name in ['research/implementation-log.md','research/model-source-inbox.json']:
    p=R/name;dest=D/'before-format'/name;dest.parent.mkdir(parents=True,exist_ok=True);assert not dest.exists();dest.write_bytes(p.read_bytes());backups[name]=rec(dest)
p=R/'research/model-source-inbox.json';before=p.read_bytes();lines=before.splitlines(keepends=True)
for line_no in [1557,1558,1613]:
    old=lines[line_no-1];assert old.endswith(b'\r\n')
    lines[line_no-1]=old[:-2]+b'\n'
p.write_bytes(b''.join(lines));assert json.loads(p.read_bytes())==json.loads(before)
p=R/'research/implementation-log.md';b=p.read_bytes();p.write_bytes(b.rstrip(b'\r\n')+b'\n')
assert p.read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
after=subprocess.run(['git','diff','--check'],cwd=R,capture_output=True,text=True,encoding='utf8');assert after.returncode==0,after.stdout
old=json.loads((D/'maintenance-preservation.json').read_bytes())
changes={}
for name,detail in old['changes'].items():
    original=(D/'before'/name).read_bytes()
    assert hashlib.sha256(original).hexdigest()==detail['before_sha256']
    changes[name]={**detail,'after_sha256':rec(R/name)['sha256']}
save(D/'maintenance-preservation-v2.json',{'passed':True,'initial_record':rec(D/'maintenance-preservation.json'),'format_before':backups,'repairs':'Remove CR on three newly changed JSON lines in mixed-line-ending file and one new trailing blank line. JSON semantics unchanged; original maintenance snapshots retained.','changes':changes,'git_diff_check_passed':True})
accept=R/'research/hunyuan-image-primary-acceptance-v1.json';data=json.loads(accept.read_bytes())
data['evidence']['final_maintenance']=rec(D/'maintenance-preservation-v2.json')
accept.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print({'format_repairs':4,'git_diff_check':True,'JSON_semantics_unchanged':True})
