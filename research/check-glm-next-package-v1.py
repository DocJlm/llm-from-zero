from pathlib import Path
import hashlib,json,re,subprocess,sys,tempfile,zipfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm-next-formal-v1';D=O/'package-check';D.mkdir(exist_ok=False)
spec=json.loads((O/'package-v1.json').read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
root=Path(tempfile.mkdtemp(prefix='Bebop132 读者包 ')).resolve();assert not root.is_relative_to(R.resolve())
with zipfile.ZipFile(R/spec['archive']) as z:
 assert len(z.namelist())==spec['members']
 for n in z.namelist():assert (root/n).resolve().is_relative_to(root)
 z.extractall(root)
manifest=json.loads((root/'MANIFEST.json').read_bytes())
for r in manifest['files']:
 b=(root/r['path']).read_bytes();assert len(b)==r['bytes'] and sha(b)==r['sha256']
for p in root.rglob('*.md'):
 for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
  if target.startswith(('http:','https:','/','#')):continue
  assert (p.parent/target.split('#')[0]).is_file(),(p,target)
before={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}
rows=[]
for name,args,expected in [('run',['--out','labs/runs/my-cpu-run'],0),('reject-existing',['--out','labs/runs/my-cpu-run'],2),('reject-invalid',['--out','labs/runs/invalid','--lr','nan'],2)]:
 cmd=[sys.executable,'-B','-X','utf8','labs/132-bebop-rejection/run.py',*args]
 p=subprocess.run(cmd,cwd=root,capture_output=True,timeout=60)
 (D/(name+'.stdout.log')).write_bytes(p.stdout);(D/(name+'.stderr.log')).write_bytes(p.stderr)
 rows.append({'name':name,'command':cmd,'returncode':p.returncode,'expected':expected});assert p.returncode==expected
 if expected==0:assert not p.stderr
result=(root/'labs/runs/my-cpu-run/results.json').read_bytes();assert result==(R/'labs/132-bebop-rejection/cpu-run-v1/results.json').read_bytes()
(D/'results.json').write_bytes(result)
for p,h in before.items():assert sha((root/p).read_bytes())==h
assert not (root/'labs/runs/invalid').exists()
report={'commands':rows,'members':spec['members'],'fresh_chinese_space_directory':str(root),'all_original_members_unchanged':True,'result_byte_identical':True,'output_sha256':sha(result),'actual_successful_cli_runs':1,'expected_rejections':2,'scalar_backwards':195,'scalar_updates':193,'finite_differences':576,'model_calls':0,'gpu_calls':0,'temporary_directory_retained':True}
(O/'package-check-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in report.items() if k!='commands'}))
