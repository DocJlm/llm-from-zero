from pathlib import Path
import subprocess,json,sys
D=Path(__file__).resolve().parent;package=json.loads((D/'package-core-v1.json').read_bytes());dest=Path(package['unpacked_outside_repo'])
assert json.loads((D/'portable-verification-v1.json').read_bytes())['passed']
script='''from pathlib import Path
import json
import common,glyphs,render,codec,dataset,oracle,model,reference
root=Path.cwd().resolve();mods=[common,glyphs,render,codec,dataset,oracle,model,reference]
paths={m.__name__:str(Path(m.__file__).resolve()) for m in mods}
assert all(Path(p).is_relative_to(root) for p in paths.values())
print(json.dumps({'passed':True,'module_origins':paths,'existing_dependency_runtime_used':True}))
'''
r=subprocess.run([sys.executable,'-B','-X','utf8','-c',script],cwd=dest,capture_output=True,text=True,encoding='utf8')
with (D/'portable-imports.log').open('x',encoding='utf8') as f:f.write(r.stdout+r.stderr)
assert r.returncode==0,r.stderr
with (D/'portable-imports.json').open('x',encoding='utf8') as f:json.dump(json.loads(r.stdout),f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'modules':8})
