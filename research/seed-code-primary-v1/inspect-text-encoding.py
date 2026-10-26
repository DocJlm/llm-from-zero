from pathlib import Path
import json,re
D=Path(__file__).resolve().parent;R=D.parents[1]
p=R/'.references/seed-code-primary-v1/extracted/seed-coder-v2/raw.txt'
s=p.read_bytes().decode('utf8','surrogatepass');rows=[]
for m in re.finditer('[\ud800-\udfff]',s):
    i=m.start();rows.append({'page':s[:i].count('\f')+1,'codepoint':hex(ord(m.group())),
        'context_ascii':s[max(0,i-30):i+31].encode('unicode_escape').decode('ascii')})
(D/'text-encoding-diagnostic.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'surrogate_codepoints':len(rows),'first':rows[:12]},indent=2))
