from pathlib import Path
import json,subprocess,sys
D=Path(__file__).resolve().parent;version=sys.argv[1];begin=int(sys.argv[2]) if len(sys.argv)>2 else 0;plan=json.loads((D/'matrix-plan.json').read_bytes());records=[]
for i,file in list(enumerate(plan['files']))[begin:]:
    label=Path(file).stem+'-'+version
    run=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'pw-run.py'),label,file],capture_output=True)
    if run.returncode:raise RuntimeError(run.stdout.decode('utf8','replace')+run.stderr.decode('utf8','replace'))
    x=json.loads((D/(label+'.json')).read_bytes());assert x['passed'];records.append({'label':label,'slug':x['slug'],'states':x['states'],'scrolling':x['scrolling']})
    print(json.dumps({'finished':i+1,'total':len(plan['files']),**records[-1]},ensure_ascii=False),flush=True)
with (D/f'matrix-{version}-summary.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'records':records,'states':sum(x['states'] for x in records)},f,ensure_ascii=False,indent=2);f.write('\n')
