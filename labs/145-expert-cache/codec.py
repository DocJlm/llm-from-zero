"""Fixed UTF-8 bytes; role markers never come from matching text delimiters."""
from common import require,digest
PAD,BOS,USER,ANSWER,EOS=range(5);OFFSET=5;VOCAB=261
IDENTITY=digest({'codec':'utf8-byte-v1','offset':OFFSET,'vocab':VOCAB,'markers':[PAD,BOS,USER,ANSWER,EOS]})
def encode(text):require(isinstance(text,str),'Text required');return [b+OFFSET for b in text.encode('utf8')]
def decode(ids):
 require(all(type(i) is int and OFFSET<=i<VOCAB for i in ids),'Non-byte token in text');return bytes(i-OFFSET for i in ids).decode('utf8',errors='strict')
def prefix(prompt):return [BOS,USER]+encode(prompt)+[ANSWER]
def supervised(prompt,answer,context=256):
 require(isinstance(answer,str) and bool(answer),'Empty answer');p=prefix(prompt);full=p+encode(answer)+[EOS]
 require(len(full)-1<=context,'Example exceeds context; do not truncate targets');x=full[:-1];y=[value if i+1>=len(p) else -100 for i,value in enumerate(full[1:])]
 require(any(v!=-100 for v in y),'No supervised targets');return {'x':x,'y':y,'targets':sum(v!=-100 for v in y)}
