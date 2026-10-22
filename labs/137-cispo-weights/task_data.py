"""Deterministic original arithmetic worlds and strict captured-response contracts."""
import hashlib,json
VOCAB=['PAD','BOS','EOS','Q','+','=','ANS','RECHECK','WORK','SEP']+list('0123456789')
TOKEN={name:i for i,name in enumerate(VOCAB)}
def validate_world(a,b):
    if type(a) is not int or type(b) is not int or not 0<=a<=b<=99:
        raise ValueError('world requires integer 0 <= a <= b <= 99')
def encode(words):return [TOKEN[x] for x in words]
def prompt(a,b,swap=False):
    validate_world(a,b)
    if type(swap) is not bool:raise ValueError('swap must be boolean')
    x,y=(b,a) if swap else (a,b)
    return encode(['BOS','Q',*f'{x:02d}','+',*f'{y:02d}','='])
def teacher(a,b,long=False):
    validate_world(a,b)
    answer=list(str(a+b));prefix=[]
    if long:
        for label in ['WORK','RECHECK']:prefix += [label,*f'{a:02d}','+',*f'{b:02d}','=',*answer,'SEP']
    return encode(prefix+['ANS',*answer,'EOS'])
def worlds():
    rows=[]
    for a in range(100):
        for b in range(a,100):
            key=f'm1-world-v1:137:{a:02d}:{b:02d}'
            rows.append({'world_id':f'w-{a:02d}-{b:02d}','a':a,'b':b,'answer':a+b,'split_key':hashlib.sha256(key.encode()).hexdigest()})
    rows.sort(key=lambda x:x['split_key'])
    for i,row in enumerate(rows):row['split']='SFT' if i<1010 else 'RL' if i<4040 else 'validation' if i<4545 else 'test'
    return rows
def evaluate_response(a,b,ids,*,stop_reason,max_response):
    """Reject corrupt capture metadata; score well-formed captured model actions."""
    validate_world(a,b)
    if type(max_response) is not int or not 1<=max_response<=256:raise ValueError('max_response must be integer in [1,256]')
    if not isinstance(ids,list) or not ids or any(type(i) is not int or not 0<=i<len(VOCAB) for i in ids):raise ValueError('invalid token IDs')
    if len(ids)>max_response:raise ValueError('response exceeds declared cap')
    eos=TOKEN['EOS']
    if stop_reason=='length':
        if len(ids)!=max_response or eos in ids:raise ValueError('length stop contradicts capture')
        return {'reward':-.2,'correct':False,'reason':'length_truncation','response_tokens':len(ids)}
    if stop_reason!='eos' or ids[-1]!=eos or ids.count(eos)!=1:raise ValueError('EOS stop contradicts capture')
    words=[VOCAB[i] for i in ids[:-1]];reason='invalid_format';value=None
    if words.count('ANS')==1:
        i=words.index('ANS');prefix=words[:i];answer=words[i+1:]
        allowed=set(['WORK','RECHECK','SEP','+','=']+list('0123456789'))
        if all(x in allowed for x in prefix) and 1<=len(answer)<=3 and all(x.isdigit() for x in answer):
            text=''.join(answer)
            if text=='0' or not text.startswith('0'):
                value=int(text);reason='correct' if value==a+b else 'wrong_answer'
    return {'reward':1.0 if reason=='correct' else 0.0,'correct':reason=='correct','reason':reason,'parsed_answer':value,'response_tokens':len(ids)}
def population_advantages(rewards):
    if len(rewards)<2:raise ValueError('at least two responses per group')
    import math
    if any(type(r) not in [int,float] or not math.isfinite(r) for r in rewards):raise ValueError('finite numeric rewards required')
    mean=sum(rewards)/len(rewards);variance=sum((r-mean)**2 for r in rewards)/len(rewards)
    if variance==0:raise ValueError('zero variance group must be rejected/resampled')
    return [(r-mean)/math.sqrt(variance) for r in rewards]
def json_bytes(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
