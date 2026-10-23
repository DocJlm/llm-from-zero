from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=(R/'output/playwright/hunyuan-dense-a13b-formal').resolve();T=(R/'tmp/hunyuan-dense-a13b-formal-browser-v1').resolve()
assert O.is_relative_to(R.resolve()) and T.is_relative_to(R.resolve()) and not T.exists()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
record=json.loads((D/'archive-check.json').read_bytes());expected={Path(x['original']).name:x['sha256'] for x in record['screenshots']};expected[Path(record['download']['path']).name]=record['download']['sha256'];assert {p.name for p in O.iterdir()}==set(expected) and len(expected)==39
for name,h in expected.items():
 p=(O/name).resolve();assert p.parent==O and p.is_file() and sha(p)==h
T.mkdir(parents=True,exist_ok=False);rows=[]
for name,h in expected.items():
 source=(O/name).resolve();dest=(T/name).resolve();assert source.parent==O and dest.parent==T and not dest.exists();source.replace(dest);assert sha(dest)==h;rows.append({'original':source.relative_to(R).as_posix(),'current':dest.relative_to(R).as_posix(),'sha256':h})
assert not list(O.iterdir())
result={'passed':True,'source_and_destination_resolved_inside_workspace':True,'recursive_move_delete':False,'individual_files_moved':39,'screenshots_also_committed_in':'research/hunyuan-dense-a13b-formal-v1/browser-v1','files':rows,'old_unrelated_directories_touched':False}
with (D/'archive-completion.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'individual_files_moved':39,'temporary_root':str(T)})
