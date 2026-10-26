from pathlib import Path
import json,sys
D=Path(__file__).resolve().parent;source=D/sys.argv[1];target=D/'reading-progress.jsonl'
rows=json.loads(source.read_bytes());old=[json.loads(x) for x in target.read_text('utf-8').splitlines()] if target.exists() else []
seen={x['id'] for x in old};assert all(x['id'] not in seen and x['observation'].strip() for x in rows)
assert len({x['id'] for x in rows})==len(rows)
with target.open('a',encoding='utf-8',newline='\n') as f:
    for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
print('Recorded actual reading observations:',len(rows),'total:',len(old)+len(rows))
