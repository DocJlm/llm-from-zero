from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
files=['easy-vibe-root-15.jsonl','foundations-005.jsonl','language-batch09e.jsonl','language-batch10a.jsonl','language-batch11o.jsonl','language-batch11p.jsonl','language-batch28b.jsonl','language-batch30a.jsonl','systems-batch143-multi-role-workflow-and-schema-evidence.jsonl','systems-batch35-self04.jsonl','systems-batch41-self02.jsonl','systems-batch42-self01.jsonl','systems-batch42-self02.jsonl']
rows=[]
for name in files:
 p=R/'research/reading'/name
 for n,line in enumerate(p.read_bytes().splitlines(),1):
  s=line.decode()
  if 'minimax' not in s.lower():continue
  data=json.loads(s)
  row={'record_file':p.relative_to(R).as_posix(),'line':n,'raw_row_sha256':hashlib.sha256(line).hexdigest(),
   'existing':{k:data[k] for k in ['repository','commit','path','status','read_scope','knowledge_points','technical_caveats'] if k in data},
   'new_full_read_credit':False,'classification_pending_human_review':True}
  rows.append(row)
(D/'existing-reading-hits.json').write_bytes((json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(rows,ensure_ascii=False))
