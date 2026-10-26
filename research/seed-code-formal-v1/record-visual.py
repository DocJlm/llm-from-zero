from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'output/playwright/seed-code-formal-v1'
observations=json.loads((D/'visual-observations.json').read_bytes());assert observations
files=[]
for p in sorted(P.glob('*.png')):files.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
for row in observations:assert (P/row['name']).is_file() and row['observation'].strip()
out={'passed':True,'generated_screenshots':len(files),'viewed_files':observations,'files':files,'scope':'Actual viewed files explicitly listed; generated screenshots are not automatically counted as viewed','initial_views_are_pre_repair':True,'initial_runtime_defect':'repair-record.json','final_runtime_evidence':'browser-runtime-final-v1.json'}
(D/'visual-review.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'generated':len(files),'actually_viewed':len(observations)}))
