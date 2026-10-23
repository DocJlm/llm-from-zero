"""Original byte/structure protocol; auto must generate its SHORT/TRACE choice."""
import re
from common import require,digest,integer
PAD,BOS,EOS,USER,ASSISTANT,SHORT,TRACE,THINK_OPEN,THINK_CLOSE,ANSWER_OPEN,ANSWER_CLOSE=range(11)
OFFSET=11;VOCAB=267;MODES={'short':SHORT,'trace':TRACE}
NAMES=['PAD','BOS','EOS','USER','ASSISTANT','SHORT','TRACE','THINK_OPEN','THINK_CLOSE','ANSWER_OPEN','ANSWER_CLOSE']
IDENTITY=digest({'schema':'bytes147-v2','names':NAMES,'offset':OFFSET,'vocab':VOCAB,'normalization':'none','auto_choice':'generated_first_structural_token','canonical_answer_range':[-100,100]})
def encode(text):require(isinstance(text,str),'Text');return [b+OFFSET for b in text.encode('utf8')]
def decode(ids):
 require(isinstance(ids,list) and all(integer(i,OFFSET,VOCAB-1) for i in ids),'Byte IDs');return bytes(i-OFFSET for i in ids).decode('utf8',errors='strict')
def valid_answer(s):return isinstance(s,str) and (s=='NA' or (bool(re.fullmatch(r'(?:0|-?[1-9][0-9]{0,2})(?:,(?:0|-?[1-9][0-9]{0,2}))?',s)) and all(abs(int(v))<=100 for v in s.split(','))))
def prefix(prompt,mode):
 require(mode in ['short','trace','auto'],'Mode');return [BOS,USER]+encode(prompt)+[ASSISTANT]+([] if mode=='auto' else [MODES[mode]])
def target(mode,answer,certificate,teacher_mode=None):
 require(mode in ['short','trace','auto'] and valid_answer(answer),'Mode/answer');chosen=teacher_mode if mode=='auto' else mode;require(chosen in MODES and isinstance(certificate,str) and certificate,'Chosen mode/certificate')
 return ([MODES[chosen]] if mode=='auto' else [])+[THINK_OPEN]+(encode(certificate) if chosen=='trace' else [])+[THINK_CLOSE,ANSWER_OPEN]+encode(answer)+[ANSWER_CLOSE,EOS]
def supervised(prompt,mode,answer,certificate,teacher_mode=None,context=512):
 p=prefix(prompt,mode);t=target(mode,answer,certificate,teacher_mode);full=p+t;require(integer(context,1) and len(full)-1<=context,'Example exceeds context; no silent truncation')
 start=len(p)+t.index(ANSWER_OPEN)+1;x=full[:-1];y=[v if i+1>=len(p) else -100 for i,v in enumerate(full[1:])];mask=[i+1>=start for i in range(len(x))]
 return {'x':x,'y':y,'answer_mask':mask,'targets':len(t),'answer_targets':sum(mask),'chosen_mode':teacher_mode if mode=='auto' else mode}
class Parser:
 def __init__(self,mode):
  require(mode in ['short','trace','auto'],'Mode');self.requested=mode;self.mode=None if mode=='auto' else mode;self.phase='choice' if mode=='auto' else 'think_open';self.trace=[];self.answer=[];self.error=None;self.consumed=0
 def fail(self,s):
  if self.error is None:self.error=s
 def feed(self,tokens):
  require(isinstance(tokens,list),'Token list')
  for t in tokens:
   self.consumed+=1
   if self.error:continue
   if not integer(t,0,VOCAB-1):self.fail('invalid_id');continue
   if self.phase=='done':self.fail('trailing_after_eos');continue
   if self.phase=='choice':
    if t in [SHORT,TRACE]:self.mode='short' if t==SHORT else 'trace';self.phase='think_open'
    else:self.fail('missing_structural_choice')
   elif self.phase=='think_open':
    if t==THINK_OPEN:self.phase='think'
    else:self.fail('expected_think_open')
   elif self.phase=='think':
    if t==THINK_CLOSE:self.phase='answer_open'
    elif t>=OFFSET:self.trace.append(t)
    else:self.fail('marker_in_trace')
   elif self.phase=='answer_open':
    if t==ANSWER_OPEN:self.phase='answer'
    else:self.fail('expected_answer_open')
   elif self.phase=='answer':
    if t==ANSWER_CLOSE:self.phase='eos'
    elif t>=OFFSET:self.answer.append(t)
    else:self.fail('marker_in_answer')
   elif self.phase=='eos':
    if t==EOS:self.phase='done'
    else:self.fail('expected_eos')
  return self
 def state(self):return {'requested':self.requested,'mode':self.mode,'phase':self.phase,'trace_ids':list(self.trace),'answer_ids':list(self.answer),'error':self.error,'consumed':self.consumed}
 def finish(self):
  if self.error:return {'parseable':False,'error':self.error}
  if self.phase!='done':return {'parseable':False,'error':'incomplete_'+self.phase}
  try:trace=decode(self.trace);answer=decode(self.answer)
  except (ValueError,UnicodeDecodeError):return {'parseable':False,'error':'invalid_utf8'}
  if not valid_answer(answer):return {'parseable':False,'error':'noncanonical_answer'}
  if self.mode=='short' and trace:return {'parseable':False,'error':'nonempty_short_trace'}
  if self.mode=='trace' and not trace:return {'parseable':False,'error':'empty_trace'}
  return {'parseable':True,'requested_mode':self.requested,'mode':self.mode,'answer':answer,'certificate':trace}
def parse(tokens,mode):return Parser(mode).feed(tokens).finish()
def display(tokens):
 out=[];buffer=[]
 for t in tokens:
  if integer(t,OFFSET,VOCAB-1):buffer.append(t-OFFSET)
  else:
   if buffer:out.append(bytes(buffer).decode('utf8',errors='replace'));buffer=[]
   out.append('<'+(NAMES[t] if integer(t,0,OFFSET-1) else 'INVALID')+'>')
 if buffer:out.append(bytes(buffer).decode('utf8',errors='replace'))
 return ''.join(out)
