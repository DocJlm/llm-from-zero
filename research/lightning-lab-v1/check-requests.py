from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/lightning-lab-v1';L=R/'labs/136-lightning-state';rows=[]
for lang in ['english','chinese']:
 dest=C/(lang+'-requests');assert not dest.exists()
 p=subprocess.run([sys.executable,'-B','-X','utf8',str(L/'make-requests.py'),'--dataset',str(C/(lang+'-2048.jsonl')),'--out',str(dest)],capture_output=True)
 assert p.returncode==0,p.stderr.decode()
 requests=[json.loads(x) for x in (dest/'requests.jsonl').read_text(encoding='utf8').splitlines()]
 assert len(requests)==30 and all(set(x)=={'case_id','messages'} for x in requests)
 scores=json.loads((D/(lang+'-adapter-cli/scores.json')).read_bytes())
 assert {x['case_id'] for x in requests}=={x['case_id'] for x in scores['cases']}
 rows.append({'language':lang,'cases':30,'exit_code':0,'request_sha256':hashlib.sha256((dest/'requests.jsonl').read_bytes()).hexdigest(),'no_separate_label_field':True,'matches_scoring_ids':True,'model_calls':0})
(D/'request-export-check.json').write_text(json.dumps({'script_sha256':hashlib.sha256((D/'check-requests.py').read_bytes()).hexdigest(),'request_exporter_sha256':hashlib.sha256((L/'make-requests.py').read_bytes()).hexdigest(),'runs':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(rows))
