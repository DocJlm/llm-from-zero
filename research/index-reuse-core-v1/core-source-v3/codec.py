"""Byte content is distinct from program-injected structure IDs."""
import re
from common import require,integer
PAD,BOS,USER,ASSIST,DIRECT,EVIDENCE,PATH,ANSWER,END_FIELD,EOS=range(256,266)
VOCAB=266
COLORS=('BLUE','RED','GREEN','YELLOW','WHITE','BLACK','PINK','GOLD')
ANSWERS=COLORS+('TRUE','FALSE','NA')+tuple(f'{b}.C{i}' for b in 'UV' for i in range(4))
def text(s):require(type(s) is str,'String required');return list(s.encode('utf8'))
def prompt(s,mode):require(mode in ('direct','evidence'),'Mode');return [BOS,USER,DIRECT if mode=='direct' else EVIDENCE]+text(s)+[ASSIST]
def path_string(ids):return '['+','.join(ids)+']'
def valid_path(s,answer=False):
 if not re.fullmatch(r'\[(?:E(?:0[0-9]|1[0-9]|2[0-3])(?:,E(?:0[0-9]|1[0-9]|2[0-3]))*)?\]',s):return False
 values=[] if s=='[]' else s[1:-1].split(',');return len(set(values))==len(values) and (len(values)==3 if answer else len(values)<=6)
def valid_answer(s):return s in ANSWERS or valid_path(s,True)
def target(answer,evidence,mode):
 require(valid_answer(answer) and mode in ('direct','evidence'),'Answer/mode');p=path_string(evidence);require(valid_path(p),'Evidence')
 return ([PATH]+text(p)+[END_FIELD] if mode=='evidence' else [])+[ANSWER]+text(answer)+[EOS]
def path_prefix(s,answer=False):
 if not s:return True
 if s[0]!='[':return False
 if s.endswith(']'):return valid_path(s,answer)
 if ']' in s:return False
 chunks=s[1:].split(',');done=chunks[:-1];last=chunks[-1];limit=3 if answer else 6
 if any(not re.fullmatch(r'E(?:0[0-9]|1[0-9]|2[0-3])',x) for x in done) or len(set(done))!=len(done) or len(done)>=limit:return False
 if not last:return True
 candidates=[f'E{i:02d}' for i in range(24) if f'E{i:02d}' not in done]
 return any(x.startswith(last) for x in candidates)
def answer_prefix(s):return any(x.startswith(s) for x in ANSWERS) or path_prefix(s,True)
def parse(ids,mode,complete=True):
 require(type(ids) is list and all(integer(x,0,VOCAB-1) for x in ids),'Token sequence');require(mode in ('direct','evidence'),'Mode')
 if not ids:require(not complete,'Empty output');return None
 remaining=ids[:];evidence=None
 if mode=='evidence':
  require(remaining.pop(0)==PATH,'PATH first');i=next((i for i,x in enumerate(remaining) if x>=256),len(remaining));s=bytes(remaining[:i]).decode('utf8','strict')
  if i==len(remaining):require(not complete and path_prefix(s),'Evidence prefix');return None
  require(remaining[i]==END_FIELD and valid_path(s),'Evidence closure');evidence=[] if s=='[]' else s[1:-1].split(',');remaining=remaining[i+1:]
  if not remaining:require(not complete,'Missing answer');return None
 require(remaining.pop(0)==ANSWER,'ANSWER first');i=next((i for i,x in enumerate(remaining) if x>=256),len(remaining));s=bytes(remaining[:i]).decode('utf8','strict')
 if i==len(remaining):require(not complete and answer_prefix(s),'Answer prefix');return None
 require(remaining[i:]==[EOS] and valid_answer(s),'Answer closure');return {'answer':s,'evidence':evidence}
