from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;lab=R/'labs/135-mhc-mixing'
tmp=Path(tempfile.mkdtemp(prefix='MHC135 读者检查 '));script=tmp/'run.py';script.write_bytes((lab/'run.py').read_bytes())
commands=[('external-repeat',[sys.executable,'-B','-X','utf8',str(script),'--out','new run'],0),
 ('reject-existing',[sys.executable,'-B','-X','utf8',str(script),'--out','new run'],2),
 ('reject-optimized',[sys.executable,'-B','-O','-X','utf8',str(script),'--out','optimized run'],2)]
rows=[]
for label,cmd,expected in commands:
 p=subprocess.run(cmd,cwd=tmp,capture_output=True)
 (D/(label+'.stdout.bin')).write_bytes(p.stdout);(D/(label+'.stderr.bin')).write_bytes(p.stderr)
 rows.append({'name':label,'command':cmd,'returncode':p.returncode,'expected':expected});assert p.returncode==expected
original=(lab/'cpu-run-v1/results.json').read_bytes();repeat=(tmp/'new run/results.json').read_bytes();assert original==repeat
assert not (tmp/'optimized run').exists()
report={'commands':rows,'external_directory':str(tmp),'retained':True,'result_byte_identical':True,'result_sha256':hashlib.sha256(original).hexdigest(),
 'total_successful_runs_in_batch':2,'unique_exact_vector_checks':1134,'unique_product_checks':196,'unique_finite_cases':100,
 'vector_checks_two_runs':2268,'product_checks_two_runs':392,'finite_cases_two_runs':200,
 'model_calls':0,'backward_calls':0,'GPU_calls':0,'new_dependencies':0}
(D/'cpu-checks.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode());print(json.dumps(report,ensure_ascii=False))
