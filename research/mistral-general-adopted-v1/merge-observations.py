import json
from pathlib import Path
D=Path(__file__).resolve().parent
p=D/'read-notes.json';a=json.loads(p.read_text('utf8'));b=json.loads((D/'reading-additions-02.json').read_text('utf8'))
for kind in ('full_files','mapped_files_changes_actually_read'):a[kind].update(b[kind])
for repo,note in b['system_prompts_read'].items():a['full_files'][f'hf/{repo}/SYSTEM_PROMPT.txt']=note
a['notes'].extend(x for x in b['limitations'] if x not in a['notes'])
p.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n','utf8')
print('Observed reading merged; source acquisition status remains unchanged.')
