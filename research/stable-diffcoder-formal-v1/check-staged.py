from pathlib import Path
import json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
p=subprocess.run(['git','-c','core.whitespace=trailing-space,space-before-tab,cr-at-eol','diff','--cached','--check'],cwd=R,capture_output=True)
issues=[]
for line in p.stdout.decode('utf-8').splitlines():
    m=re.match(r'^(.*?):(\d+): (.*)$',line)
    if m:issues.append({'path':m[1],'line':int(m[2]),'message':m[3]})
assert {(x['path'],x['message']) for x in issues}=={('research/stable-diffcoder-formal-v1/browser-close-v1.log','new blank line at EOF.'),('research/stable-diffcoder-formal-v1/browser-visual-v1.log','new blank line at EOF.')}
names=subprocess.check_output(['git','diff','--cached','--name-only'],cwd=R,text=True).splitlines();assert not any(x.startswith('.references/') for x in names)
assert not subprocess.check_output(['git','diff','--name-only'],cwd=R).strip()
obj={'staged_files_checked':len(names),'git_whitespace_exit':p.returncode,'new_source_whitespace_errors':0,'preserved_raw_log_exceptions':issues,'snapshots_staged':False,'browser_and_preview_closed':True,'note':'Keep original close/failure tool output bytes, including terminal blank line; do not normalize historical evidence.'}
(D/'staged-check.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps(obj,ensure_ascii=False,indent=2))
