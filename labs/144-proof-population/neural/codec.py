"""Frozen lossless JSON tokenizer: known JSON strings plus UTF-8 byte fallback.

Numbers are sequences of actual digit tokens, never rounded scalar features.
Long sequences use a declared rolling 256-token context, without dropping targets.
"""
import json
from runtime import canonical,digest,require,integer
PAD=0;BOS=1;EOS=2;ANSWER=3;OFFSET=4
STRINGS=['id','kind','domain','left','right','closed','increment','base','ring','induction','Z','N0','int','var','add','mul','neg','shift','at','expand','divide','schema','certificate-v1','problem_sha256','steps','conclusions','style','rule','inputs','expression','coefficients','step_left','step_right','step','code','reason','verdict','errors','no_errors','minor_gaps','has_errors','fundamentally_wrong','coefficient','equality','missing','goal','reference','bounds','short','task','problem','candidate','critique','mode','siblings','G','V','F','PATCH','REWRITE']
PIECES=[canonical(s).encode() for s in STRINGS]
TOKENS={p:OFFSET+256+i for i,p in enumerate(PIECES)}
VOCAB=OFFSET+256+len(PIECES)
SPEC={'version':'proof-json-tokenizer-v1','specials':{'PAD':PAD,'BOS':BOS,'EOS':EOS,'ANSWER':ANSWER},'byte_offset':OFFSET,'known_JSON_strings':STRINGS,'vocab_size':VOCAB,'number_encoding':'individual UTF-8 digit/sign bytes','context':256}
IDENTITY=digest(SPEC)
def encode_text(text):
 data=text.encode('utf8');out=[];i=0
 while i<len(data):
  found=None
  if data[i]==34:
   for piece in PIECES:
    if data.startswith(piece,i):found=piece;break
  if found is None:out.append(data[i]+OFFSET);i+=1
  else:out.append(TOKENS[found]);i+=len(found)
 return out
def encode(obj):return encode_text(canonical(obj))
def decode(ids):
 out=bytearray()
 for token in ids:
  require(integer(token,OFFSET,VOCAB-1),'Special or invalid token inside decoded text')
  out.extend(bytes([token-OFFSET]) if token<OFFSET+256 else PIECES[token-OFFSET-256])
 return out.decode('utf8',errors='strict')
def prompt(task,problem,candidate=None,critique=None,mode=None,siblings=None):
 obj={'task':task,'problem':problem}
 if candidate is not None:obj['candidate']=candidate
 if critique is not None:obj['critique']=critique
 if mode is not None:obj['mode']=mode
 if siblings is not None:obj['siblings']=siblings
 return [BOS]+encode(obj)+[ANSWER]
def response(obj,stage):
 # V emits [verdict, errors]. The verdict token is a separate loss group.
 if stage=='V':
  a=encode_text('[')+encode(obj['verdict']);b=encode_text(',')+encode(obj['errors'])+encode_text(']')+[EOS]
  return a+b,[1]*len(a)+[2]*len(b)
 ids=encode(obj)+[EOS];return ids,[0]*len(ids)
def decode_response(ids,stage):
 require(bool(ids) and ids[-1]==EOS,'Generation did not finish with EOS')
 from common import loads
 obj=loads(decode(ids[:-1]))
 if stage=='V':
  require(type(obj) is list and len(obj)==2 and obj[0] in ['no_errors','minor_gaps','has_errors','fundamentally_wrong'] and type(obj[1]) is list,'Invalid learned-verifier schema')
  require((obj[0]=='no_errors')==(not obj[1]),'Inconsistent learned verdict/errors')
  for e in obj[1]:require(type(e) is dict and set(e)=={'step','code','reason'} and (e['step'] is None or integer(e['step'],0,255)) and type(e['code']) is str and type(e['reason']) is str and bool(e['reason']),'Invalid learned critique')
  return {'verdict':obj[0],'errors':obj[1]}
 require(type(obj) is dict,'Certificate must be an object');return obj
def windows(prefix,target,groups,context=256,stride=128):
 require(0<stride<=context and len(target)==len(groups) and prefix,'Invalid window contract')
 sequence=prefix+target;result=[]
 for offset in range(0,len(target),stride):
  begin=len(prefix)+offset;end=min(len(sequence),begin+stride);start=max(0,end-context-1)
  x=sequence[start:end-1];y=[-100]*len(x);g=[-1]*len(x)
  for j in range(begin,end):y[j-1-start]=sequence[j];g[j-1-start]=groups[j-len(prefix)]
  result.append({'x':x,'y':y,'groups':g,'output_offset':offset})
 require(sum(sum(t!=-100 for t in row['y']) for row in result)==len(target),'Dropped or repeated supervised target')
 return result
