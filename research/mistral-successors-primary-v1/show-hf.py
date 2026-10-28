from pathlib import Path
import json,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
rows=[json.loads(x) for x in (D/'hf-acquired.jsonl').read_text('utf8').splitlines() if x.strip()]
seen=set()
for row in rows:
 p=R/row['path']
 if row['kind']!='pinned_model_text':continue
 if sys.argv[1]=='configs' and p.name=='README.md':continue
 if sys.argv[1]!='configs' and (p.name!='README.md' or not any(x in row['repository'] for x in sys.argv[1:])):continue
 if row['sha256'] in seen:
  print(json.dumps({'byte_identical_alias_not_reprinted':row['path'],'sha256':row['sha256']}));continue
 seen.add(row['sha256'])
 print(json.dumps({'path':row['path'],'lines':row['lines'],'sha256':row['sha256']}))
 print(p.read_text('utf8'))
