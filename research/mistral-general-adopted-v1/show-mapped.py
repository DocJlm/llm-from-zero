import json,sys
from pathlib import Path
D=Path(__file__).resolve().parent;R=D.parents[1]
m=json.loads((D/'shared-maps'/sys.argv[1]).read_text('utf8'))
lines=(R/m['target']).read_text('utf8').splitlines()
lo=int(sys.argv[2]) if len(sys.argv)>2 else 1
hi=int(sys.argv[3]) if len(sys.argv)>3 else len(lines)
for x in m['ranges']:
 if x['kind']=='changed':
  a,b=x['target_lines']
  for n in range(max(a,lo),min(b,hi)+1):print(f'{n}: {lines[n-1]}')
print(json.dumps({k:v for k,v in m.items() if k!='ranges'}))
