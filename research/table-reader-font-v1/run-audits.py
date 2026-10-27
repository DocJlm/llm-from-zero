from pathlib import Path
import json,subprocess,sys,time
D=Path(__file__).resolve().parent;mode=sys.argv[1];version=sys.argv[2]
plan=json.loads((D/f'audit-{mode}-plan.json').read_bytes());records=[]
for i,file in enumerate(plan['files']):
    label=f'audit-{mode}-{i:02}-{version}'
    p=subprocess.run([sys.executable,'-B','-X','utf8',str(D/'pw-run.py'),label,file],capture_output=True)
    if p.returncode:raise RuntimeError(p.stdout.decode('utf8','replace')+p.stderr.decode('utf8','replace'))
    x=json.loads((D/(label+'.json')).read_bytes());records.append({'label':label,'passed':x['passed'],'rows':len(x['rows']),'issues':x['issue_count'],'errors':x['errors']})
    print(json.dumps({'finished':i+1,'total':len(plan['files']),**records[-1]},ensure_ascii=False),flush=True)
out={'passed':all(x['passed'] for x in records),'mode':mode,'version':version,'records':records,'issues':sum(x['issues'] for x in records),'errors':sum(len(x['errors']) for x in records)}
with (D/f'audit-{mode}-{version}-summary.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in out.items() if k!='records'}),flush=True)
sys.exit(0 if out['passed'] else 1)
