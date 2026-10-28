"""Move three exact upstream template derivatives into ignored references.
Keep the completed run's original path evidence; hashes map it to current paths.
"""
from pathlib import Path
import hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];S=R/'.references'/D.name
rows=[]
for name in json.loads((D/'embedded-template-map.json').read_text('utf8')):
 old=D/'scoped-derivatives'/name;new=S/'scoped-derivatives'/name
 assert old.resolve().is_relative_to(R.resolve()) and new.resolve().is_relative_to(S.resolve())
 b=old.read_bytes();new.parent.mkdir(exist_ok=True)
 if new.exists():assert new.read_bytes()==b
 else:new.write_bytes(b)
 rows.append(dict(former_path=old.relative_to(R).as_posix(),path=new.relative_to(R).as_posix(),sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)))
 old.unlink()
 # Empty directory deliberately retained; never recursively delete a computed path.
status=json.loads((D/'cpu-attempt2.status.json').read_text('utf8'))
now=(D/'cpu-checks.py').read_text('utf8')
prior=now.replace("oldp=S/'scoped-derivatives/", "oldp=D/'scoped-derivatives/").replace(" p=S/'scoped-derivatives'/name", " p=D/'scoped-derivatives'/name")
assert hashlib.sha256(prior.encode()).hexdigest()==status['script_sha256']
out={'sources':rows,'cpu_run_reference':'cpu-attempt2.status.json','run_script_sha256':status['script_sha256'],'current_script_sha256':hashlib.sha256(now.encode()).hexdigest(),'only_script_change':'two path roots D to S for byte-identical decoded template sources','model_logic_changed':False,'tests_not_rerun_after_path_only_relocation':True}
(D/'source-relocation.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(out,ensure_ascii=False))
