"""Clarify paired initialization without changing finite mechanism results."""
from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/113-unified-multimodal/seed-vision-v1'
old=(L/'DESIGN.md').read_bytes();needle='所有作业共用同一初始权重和训练请求顺序。'.encode()
assert old.count(needle)==1
replacement='同一种子下的六个空间/时间对照共用初始权重和训练请求顺序；三个种子分别初始化，不能把18个作业写成共用一个初始化。'.encode()
backup=D/'design-before-clarification';backup.mkdir()
for rel in ['DESIGN.md','reference-run/results.json','reference-run/manifest.json']:
    p=backup/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/rel).read_bytes())
(L/'DESIGN.md').write_bytes(old.replace(needle,replacement))
out=D/'reference-after-clarification'
subprocess.run([sys.executable,'-B','-X','utf8',str(L/'run.py'),'--out',str(out)],check=True)
subprocess.run([sys.executable,'-B','-X','utf8',str(L/'verify_saved.py'),str(out)],check=True)
assert (out/'results.json').read_bytes()==(backup/'reference-run/results.json').read_bytes()
for name in ['results.json','manifest.json']:(L/'reference-run'/name).write_bytes((out/name).read_bytes())
old_manifest=json.loads((backup/'reference-run/manifest.json').read_bytes());new_manifest=json.loads((out/'manifest.json').read_bytes())
changed=[k for k in old_manifest['sources'] if old_manifest['sources'][k]!=new_manifest['sources'][k]]
assert changed==['DESIGN.md']
row={'reason':'Three initialization seeds require pairing weights within each six-condition seed group, not across all18 jobs.',
 'design_only_clarification':True,'finite_results_byte_identical':True,'changed_source_identity':changed,
 'old_design_sha256':hashlib.sha256(old).hexdigest(),'new_design_sha256':hashlib.sha256((L/'DESIGN.md').read_bytes()).hexdigest(),
 'model_training_runs':0,'old_package_preserved':'package/seed-vision-v1.zip','new_package_required':True}
(D/'design-clarification.json').write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
script=(D/'build-package.py').read_text('utf-8')
script=script.replace("D/'package/seed-vision-v1.zip'","D/'package-v2/seed-vision-v1.zip'").replace("D/'restored-package'","D/'restored-package-v2'").replace("D/'package-check.json'","D/'package-check-v2.json'")
script=script.replace("with dest.open('xb') as f:f.write(p.read_bytes())","assert dest.read_bytes()==(D/'package/seed-vision-v1.zip').read_bytes()\nwith dest.open('wb') as f:f.write(p.read_bytes())")
(D/'build-package-v2.py').write_text(script,encoding='utf-8',newline='\n')
print(json.dumps(row))
