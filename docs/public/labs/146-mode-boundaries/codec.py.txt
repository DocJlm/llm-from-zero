"""Byte text and structural token IDs are separate channels; no delimiter scanning."""
import re
from common import require,digest,integer
PAD,BOS,EOS,USER,ASSISTANT,FAST,TRACE,THINK_OPEN,THINK_CLOSE,ANSWER_OPEN,ANSWER_CLOSE=range(11)
OFFSET=11;VOCAB=267;MODES={'fast':FAST,'trace':TRACE}
NAMES=['PAD','BOS','EOS','USER','ASSISTANT','FAST','TRACE','THINK_OPEN','THINK_CLOSE','ANSWER_OPEN','ANSWER_CLOSE']
IDENTITY=digest({'schema':'bytes146-v1','names':NAMES,'offset':OFFSET,'vocab':VOCAB,'normalization':'none'})
def encode(text):require(isinstance(text,str),'Text required');return [x+OFFSET for x in text.encode('utf8')]
def decode(ids):
 require(isinstance(ids,list) and all(integer(i,OFFSET,VOCAB-1) for i in ids),'Non-byte ID in text');return bytes(i-OFFSET for i in ids).decode('utf8',errors='strict')
def valid_answer(s):return isinstance(s,str) and (s=='NA' or (bool(re.fullmatch(r'0|-?[1-9][0-9]{0,4}',s)) and abs(int(s))<=10000))
def prefix(prompt,mode):require(mode in MODES,'Mode');return [BOS,USER]+encode(prompt)+[ASSISTANT,MODES[mode]]
def trusted_prefix(mode,setting):
 require(mode in MODES and setting in ['none','fast-empty'],'Trusted-prefix setting');return [THINK_OPEN,THINK_CLOSE] if mode=='fast' and setting=='fast-empty' else []
def target(mode,answer,certificate):
 require(mode in MODES and valid_answer(answer),'Mode/answer');require(isinstance(certificate,str) and bool(certificate),'Certificate required');return [THINK_OPEN]+(encode(certificate) if mode=='trace' else [])+[THINK_CLOSE,ANSWER_OPEN]+encode(answer)+[ANSWER_CLOSE,EOS]
def supervised(prompt,mode,answer,certificate,context=256):
 p=prefix(prompt,mode);t=target(mode,answer,certificate);full=p+t;require(integer(context,1) and len(full)-1<=context,'Example exceeds context; targets are never silently truncated')
 start=len(p)+t.index(ANSWER_OPEN)+1;x=full[:-1];y=[v if i+1>=len(p) else -100 for i,v in enumerate(full[1:])];answer_mask=[i+1>=start for i in range(len(x))];require(any(v!=-100 for v in y) and any(answer_mask),'Zero targets');return {'x':x,'y':y,'answer_mask':answer_mask,'targets':sum(v!=-100 for v in y),'answer_targets':sum(answer_mask)}
class Parser:
 """Incremental finite protocol: THINK bytes CLOSE ANSWER bytes CLOSE EOS."""
 def __init__(self,mode,trusted=None):
  require(mode in MODES,'Mode');trusted=[] if trusted is None else trusted;require(trusted==[] or (mode=='fast' and trusted==[THINK_OPEN,THINK_CLOSE]),'Untrusted prefill');self.mode=mode;self.phase='think_open';self.trace=[];self.answer=[];self.error=None;self.consumed=0
  self.feed(trusted)
 def fail(self,why):
  if self.error is None:self.error=why
 def feed(self,tokens):
  require(isinstance(tokens,list),'Token list required')
  for t in tokens:
   self.consumed+=1
   if self.error is not None:continue
   if not integer(t,0,VOCAB-1):self.fail('invalid_token_id');continue
   if self.phase=='done':self.fail('trailing_after_eos');continue
   if self.phase=='think_open':
    if t==THINK_OPEN:self.phase='think'
    else:self.fail('expected_think_open')
   elif self.phase=='think':
    if t==THINK_CLOSE:self.phase='answer_open'
    elif t>=OFFSET:self.trace.append(t)
    else:self.fail('unexpected_marker_in_trace')
   elif self.phase=='answer_open':
    if t==ANSWER_OPEN:self.phase='answer'
    else:self.fail('expected_answer_open')
   elif self.phase=='answer':
    if t==ANSWER_CLOSE:self.phase='eos'
    elif t>=OFFSET:self.answer.append(t)
    else:self.fail('unexpected_marker_in_answer')
   elif self.phase=='eos':
    if t==EOS:self.phase='done'
    else:self.fail('expected_eos')
  return self
 def state(self):return {'mode':self.mode,'phase':self.phase,'trace_ids':list(self.trace),'answer_ids':list(self.answer),'error':self.error,'consumed':self.consumed}
 def finish(self):
  if self.error:return {'parseable':False,'error':self.error}
  if self.phase!='done':return {'parseable':False,'error':'incomplete_'+self.phase}
  try:trace=decode(self.trace);answer=decode(self.answer)
  except (UnicodeDecodeError,ValueError):return {'parseable':False,'error':'invalid_utf8'}
  if not valid_answer(answer):return {'parseable':False,'error':'noncanonical_answer'}
  if self.mode=='fast' and trace:return {'parseable':False,'error':'nonempty_fast_trace'}
  if self.mode=='trace' and not trace:return {'parseable':False,'error':'empty_trace'}
  return {'parseable':True,'answer':answer,'certificate':trace,'mode':self.mode}
def parse(tokens,mode,trusted=None):return Parser(mode,trusted).feed(tokens).finish()
def display(tokens):
 parts=[];buffer=[]
 for t in tokens:
  if integer(t,OFFSET,VOCAB-1):buffer.append(t-OFFSET)
  else:
   if buffer:parts.append(bytes(buffer).decode('utf8',errors='replace'));buffer=[]
   parts.append('<'+(NAMES[t] if integer(t,0,OFFSET-1) else 'INVALID')+'>')
 if buffer:parts.append(bytes(buffer).decode('utf8',errors='replace'))
 return ''.join(parts)
