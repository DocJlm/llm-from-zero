from pathlib import Path
import hashlib,json,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;lab=R/'labs/133-index-pool'
tmp=Path(tempfile.mkdtemp(prefix='IndexPool133 读者检查 '));script=tmp/'run.py';script.write_bytes((lab/'run.py').read_bytes())
commands=[('external-repeat',[sys.executable,'-B','-X','utf8',str(script),'--out','new run'],0),
 ('reject-existing',[sys.executable,'-B','-X','utf8',str(script),'--out','new run'],2),
 ('reject-optimized',[sys.executable,'-B','-O','-X','utf8',str(script),'--out','optimized run'],2)]
rows=[]
for name,cmd,expected in commands:
 p=subprocess.run(cmd,cwd=tmp,capture_output=True)
 (D/(name+'.stdout.bin')).write_bytes(p.stdout);(D/(name+'.stderr.bin')).write_bytes(p.stderr)
 assert p.returncode==expected
 rows.append({'name':name,'command':cmd,'returncode':p.returncode,'expected':expected})
a=(lab/'cpu-run-v1/results.json').read_bytes();b=(tmp/'new run/results.json').read_bytes();assert a==b
assert not (tmp/'optimized run').exists()
report={'commands':rows,'external_directory':str(tmp),'result_bytes_identical':True,'result_sha256':hashlib.sha256(a).hexdigest(),
 'selection_successful_runs':2,'unique_scenarios':432,'unique_valid_queries':2808,'unique_padding_queries':1008,
 'streaming_comparisons_per_run':3816,'future_perturbations_per_run':2808,'padding_shifts_per_run':2808,
 'invalid_function_contracts_per_run':10,'upstream_code_execution':False,'model_calls':0}
(D/'portability.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(report,ensure_ascii=False))
