from pathlib import Path
import hashlib,json,subprocess,datetime
D=Path(__file__).resolve().parent;R=D.parents[1]
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()
assert parent=='eef1faca59b15d78efc76ae99c2e76a5acd0b4dd'
start=json.loads((D/'start.json').read_bytes());rows=[]
for rel in start['maintenance']:
 b=(R/rel).read_bytes();p=D/'before-final'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 rows.append({'path':rel,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
with (D/'final-start.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'parent_commit':parent,'recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'previous_goal_turn':'progress','goal_status':'active','maintenance':rows,'final_source_snapshot':'build-v2-source-snapshot.json','parallel_uncommitted_research':'research/magistral-primary-v1 and research/reading/magistral-primary-v1.jsonl; preserve separately'},f,ensure_ascii=False,indent=2);f.write('\n')
print('Captured current maintenance baseline for final acceptance; production sources unchanged.')
