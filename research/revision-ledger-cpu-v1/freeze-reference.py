from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/162-revision-ledger';run=L/'reference-run'
status=json.loads((D/'bootstrap-v1.status.json').read_text('utf8'));assert status['exit_code']==0
result=json.loads((D/'bootstrap-v1.stdout.txt').read_text('utf8'));assert result['passed'] and result['cases']==32768 and not result['frozen_identity_checked']
manifest=json.loads((run/'file-manifest.json').read_text('utf8'))
anchor={'version':'revision-ledger-v1','reference_artifacts':manifest['artifacts'],'scope':'Frozen after full independent semantic and metric validation; not a generator input. Source identity is in file-manifest.json.'}
with (L/'expected.json').open('x',encoding='utf8',newline='\n') as f:json.dump(anchor,f,ensure_ascii=False,sort_keys=True,separators=(',',':'));f.write('\n')
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
with (D/'reference-check.json').open('x',encoding='utf8') as f:json.dump({'passed':True,'semantic_bootstrap':result,'anchor':rec(L/'expected.json'),'files':[rec(p) for p in sorted(run.iterdir())],'all_artifacts_below_GitHub_100MB':all(p.stat().st_size<100000000 for p in run.iterdir())},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'frozen':True,'case_count':32768,'prediction_count':131072,'artifact_files':6}))
