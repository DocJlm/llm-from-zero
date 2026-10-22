from pathlib import Path
import json,zipfile
D=Path(__file__).resolve().parent
with zipfile.ZipFile(D/'lab136-lightning-state.zip') as a,zipfile.ZipFile(D/'lab136-lightning-state-v2.zip') as b:
 assert set(a.namelist())==set(b.namelist())
 changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
 assert set(changed)=={'lab136/training-design.md','lab136/MANIFEST.json'}
p=D/'package-v2-check.json';r=json.loads(p.read_bytes());r['verified_changed_members']=changed;r['all_code_results_and_reader_commands_identical_to_executed_v1']=True;p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(changed)
