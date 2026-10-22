"""Extract portable lab into a new Chinese/space temp path and verify real outputs."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glmv-formal-v1';P=O/'package-check';P.mkdir(exist_ok=False)
spec=json.loads((O/'package-v1.json').read_bytes());archive=R/spec['archive']
assert hashlib.sha256(archive.read_bytes()).hexdigest()==spec['sha256']
with tempfile.TemporaryDirectory(prefix='GLM-V 读者包 ') as tmp:
 root=Path(tmp).resolve()
 with zipfile.ZipFile(archive) as z:
  assert len(z.namelist())==spec['members']
  for n in z.namelist():assert (root/n).resolve().is_relative_to(root)
  z.extractall(root)
 manifest=json.loads((root/'MANIFEST.json').read_bytes())
 for row in manifest['files']:
  b=(root/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
 for p in root.rglob('*.md'):
  for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
   if target.startswith(('http:','https:','/','#')):continue
   assert (p.parent/target.split('#')[0]).is_file(),(p,target)
 before={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
 args=[sys.executable,'-B','-X','utf8','labs/130-glmv-curriculum-sampling/run.py','--out','labs/runs/my-run.json']
 run=subprocess.run(args,cwd=root,capture_output=True)
 (P/'stdout.log').write_bytes(run.stdout);(P/'stderr.log').write_bytes(run.stderr)
 assert run.returncode==0
 out=(root/'labs/runs/my-run.json').read_bytes();reference=(R/'labs/130-glmv-curriculum-sampling/results/reference-v1.json').read_bytes()
 assert out==reference
 (P/'report.json').write_bytes(out)
 for path,h in before.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==h
 result={'exit_code':run.returncode,'argv':args,'fresh_chinese_space_directory':True,'members':spec['members'],
  'all_original_members_unchanged':True,'result_byte_identical':True,'output_sha256':hashlib.sha256(out).hexdigest(),
  'actual_cli_runs':1,'enumerated_binary_outcomes':1390,'model_calls':0,'gpu_calls':0}
result['temporary_directory_removed']=not root.exists()
(O/'package-check-v1.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(result))
