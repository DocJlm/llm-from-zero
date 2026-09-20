"""Static notebook pager; never executes cells. Redacts credential-shaped assignments."""
import json,re,sys
from pathlib import Path
def redact(s):
 s=re.sub(r'(?i)([?&](?:apikey|api_key|access_token|token|key)=)[^&\s<>\"\']+',r'\1[REDACTED_CREDENTIAL]',s)
 s=re.sub(r"(?i)([\"']?(?:production\.key|api_key|apikey|access_token|secret_key)[\"']?\s*[:=]\s*)[\"'][^\"'\n]+[\"']",r'\1"[REDACTED_CREDENTIAL]"',s)
 return re.sub(r'(?<![A-Za-z0-9])(?:sk|ms)-[A-Za-z0-9_-]{15,}','[REDACTED_CREDENTIAL]',s)
def flatten(n,lo,hi):
 parts=[]
 for i,c in enumerate(n['cells']):
  if not lo<=i<hi:continue
  parts.append(f"\nCELL {i} {c['cell_type']}\n"+''.join(c['source']))
  for j,o in enumerate(c.get('outputs',[])):
   vs={'text':o['text']} if 'text' in o else {'error':o['traceback']} if 'traceback' in o else o.get('data',{})
   for k,v in vs.items():
    if k=='text/html':
     v=''.join(v) if isinstance(v,list) else str(v)
     v=re.sub(r'data:image/[A-Za-z0-9.+-]+;base64,[A-Za-z0-9+/=\s]+', '[EXCLUDED INLINE IMAGE BASE64]', v)
     v=re.sub(r'<(script|style|svg)\b[^>]*>.*?</\1>','[EXCLUDED RUNTIME/CSS/SVG]',v,flags=re.S|re.I)
    parts.append(f"\nOUTPUT {j} {k}\n"+(''.join(v) if isinstance(v,list) else str(v)) if k in ('text','error') or k.startswith('text/') else f"\nEXCLUDED NON-TEXT {j} {k}\n")
 return redact('\n'.join(parts))
if __name__=='__main__':
 n=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
 s=flatten(n,int(sys.argv[2]),int(sys.argv[3]));start=int(sys.argv[4]) if len(sys.argv)>4 else 0;end=int(sys.argv[5]) if len(sys.argv)>5 else len(s)
 print(f"PAGER CHARS {start}:{min(end,len(s))} OF {len(s)}");print(s[start:end])
