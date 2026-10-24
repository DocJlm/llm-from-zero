"""Small transparent byte protocol. No grammar-based answer correction."""
import json,re
from common import require
PAD,BOS,USER,ASSISTANT,IMAGE,EOS,READ,CELLS=range(8)
VOCAB=136;INSTRUCTION='Copy visible cells.';MODES={'READ':READ,'CELLS':CELLS}
ALLOWED=[EOS,8+10]+list(range(8+32,8+127))

def encode(s):
    require(isinstance(s,str) and s.isascii(),'ASCII text required')
    return [ord(c)+8 for c in s]
def decode(ids):
    require(all(type(i) is int and 8<=i<VOCAB for i in ids),'non-byte token')
    return ''.join(chr(i-8) for i in ids)
def features(merge=2):
    require(merge in [1,2],'merge must be 1 or 2');return (12//merge)*(40//merge+1)+2
def prompt(mode,merge=2):
    require(mode in MODES,'unknown mode')
    return [BOS,USER,MODES[mode]]+[IMAGE]*features(merge)+encode(INSTRUCTION)+[ASSISTANT]
def answer(cells,mode):
    require(len(cells)==6 and mode in MODES,'six cells and known mode required')
    if mode=='READ':return '|'.join('_' if a is None else '?' if a=='?' else a+' '+b for a,b in cells)
    return json.dumps([[i//3,i%3,*cell] for i,cell in enumerate(cells)],separators=(',',':'))
def parse(text,mode):
    require(mode in MODES and isinstance(text,str),'mode/text')
    if mode=='READ':
        parts=text.split('|');require(len(parts)==6,'six fields required');out=[]
        for s in parts:
            if s=='_':out.append([None,None])
            elif s=='?':out.append(['?',None])
            else:
                require(re.fullmatch('[A-Z]{4} [0-9]{2}',s) is not None,'bad visible cell');out.append([s[:4],s[5:]])
        return out
    try:rows=json.loads(text)
    except (ValueError,TypeError) as e:raise ValueError('invalid JSON') from e
    require(type(rows) is list and len(rows)==6,'six rows required');out=[]
    for i,row in enumerate(rows):
        require(type(row) is list and len(row)==4,'cell tuple')
        r,c,a,b=row;require(type(r) is int and type(c) is int and [r,c]==[i//3,i%3],'ordered unique coordinates')
        require((a is None and b is None) or (a=='?' and b is None) or (type(a) is str and re.fullmatch('[A-Z]{4}',a) is not None and type(b) is str and re.fullmatch('[0-9]{2}',b) is not None),'cell value')
        out.append([a,b])
    require(json.dumps(rows,separators=(',',':'))==text,'canonical compact JSON required')
    return out
def pack(cells,mode,merge=2):
    p=prompt(mode,merge);target=encode(answer(cells,mode))+[EOS]
    cap=512 if merge==2 else 1024
    require(len(target)<=256 and len(p)+len(target)<=cap,'budget exceeded')
    # Labels already shifted: logits at the last prompt position predict target[0].
    ids=p+target[:-1];labels=[-100]*(len(p)-1)+target
    return {'ids':ids,'labels':labels,'prompt_length':len(p)}

def parse_output(tokens,mode):
    require(type(tokens) is list and 0<len(tokens)<=256,'output budget')
    require(all(type(i) is int and i in ALLOWED for i in tokens),'allowed output tokens')
    require(tokens[-1]==EOS and tokens.count(EOS)==1,'one final EOS required')
    text=decode(tokens[:-1]);return text,parse(text,mode)
