"""CLI refusals and independent metric corruption probe in the owned ZIP sandbox."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,time
D=Path(__file__).resolve().parent;R=D.parents[1]
package=json.loads((D/'package-check.json').read_text('utf8'));assert package['passed']
root=Path(package['isolated_directory']).resolve();assert root.is_relative_to((R/'.references/revision-ledger-cpu-v1').resolve())
out=root/'isolated-run';env=os.environ.copy();env.pop('PYTHONPATH',None);env['PYTHONNOUSERSITE']='1';checks=[]
def run(label,args,needle):
 start=time.monotonic();cmd=[sys.executable,*args];result=subprocess.run(cmd,cwd=root,env=env,capture_output=True)
 (D/(label+'.stdout.txt')).write_bytes(result.stdout);(D/(label+'.stderr.txt')).write_bytes(result.stderr)
 assert result.returncode!=0 and needle in result.stderr.decode('utf8'),(label,result.returncode,result.stderr)
 checks.append({'name':label,'exit_code':result.returncode,'required_error':needle,'wall_seconds':time.monotonic()-start,'command':cmd})
run('control-optimized',['-B','-O','-X','utf8','verify_saved.py','isolated-run'],'optimized_python_not_supported')
run('control-existing-output',['-B','-X','utf8','run.py','--output','isolated-run'],'FileExistsError')
paths=[out/'metrics.json',out/'file-manifest.json',root/'expected.json'];original={p:p.read_bytes() for p in paths}
try:
 metric=json.loads(original[paths[0]]);metric['rows'][0]['exact']+=1
 payload=(json.dumps(metric,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode();paths[0].write_bytes(payload)
 row={'path':'metrics.json','bytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest()}
 for p,key in [(paths[1],'artifacts'),(paths[2],'reference_artifacts')]:
  obj=json.loads(original[p]);obj[key]=[row if x['path']=='metrics.json' else x for x in obj[key]]
  p.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n','utf8')
 run('control-metric-semantic',['-B','-X','utf8','verify_saved.py','isolated-run'],'metric_recalculation')
finally:
 for p,b in original.items():p.write_bytes(b)
for p,b in original.items():assert p.read_bytes()==b
result={'passed':True,'CLI_negative_controls':3,'checks':checks,'metric_probe_updated_both_manifest_and_anchor':True,'semantic_recalculation_rejected_corruption':True,'all_changed_sandbox_bytes_restored':True,'production_lab_modified':False,'training_steps':0,'model_forwards':0}
with (D/'controls-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
