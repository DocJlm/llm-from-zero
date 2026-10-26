"""Original exact-mask and block-cache teaching experiment; standard library only."""
from pathlib import Path
from fractions import Fraction as F
import argparse, hashlib, itertools, json, math
HERE=Path(__file__).resolve().parent
POLICIES=('raw','clipped','nonempty')

def integrate(B,k,a):
    # Integral of one particular mask layout from a to 1, expanded as a polynomial.
    return sum(F(math.comb(B-k,j)*(-1)**j,k+j+1)*(1-a**(k+j+1)) for j in range(B-k+1))

def mask_case(B,probability,policy):
    if type(B) is not int or B not in (2,4,8) or policy not in POLICIES:raise ValueError('unsupported block or policy')
    p=None if probability=='uniform' else F(probability)
    if p is not None and not 0<p<=1:raise ValueError('mask probability must be in (0,1]')
    a=F(0) if policy=='raw' else F(1,B)
    masses={}
    for bits in itertools.product((0,1),repeat=B):
        k=sum(bits);key=''.join(map(str,bits))
        if p is None:mass=(a*a**k*(1-a)**(B-k) if a else 0)+integrate(B,k,a)
        else:
            rate=max(p,a);mass=rate**k*(1-rate)**(B-k)
        masses[key]=F(mass)
    if policy=='nonempty':
        mass=masses['0'*B];masses['0'*B]=F(0)
        for i in range(B):
            key='0'*i+'1'+'0'*(B-i-1);masses[key]+=mass/B
    hist=[sum(v for s,v in masses.items() if s.count('1')==k) for k in range(B+1)]
    return {'block':B,'probability':probability,'policy':policy,'states':{k:str(v) for k,v in masses.items()},'histogram':list(map(str,hist)),'empty':str(hist[0]),'expected':str(sum(k*v for k,v in enumerate(hist))),'position_inclusion':[str(sum(v for s,v in masses.items() if s[i]=='1')) for i in range(B)]}

def cache_case(prompt_length,steps,gen_length=8,block=4):
    values=(prompt_length,steps,gen_length,block)
    if any(type(x) is not int for x in values):raise ValueError('integer arguments required')
    if not 0<=prompt_length<=64 or block not in (2,4,8) or not 0<gen_length<=64 or gen_length%block:raise ValueError('invalid length or block')
    base_blocks=gen_length//block
    if steps<=0 or steps%base_blocks or steps>256:raise ValueError('steps must be a positive multiple of base blocks, at most 256')
    rounds=steps//base_blocks;P=prompt_length;L=P+gen_length;prefill=P//block*block
    tokens=[f'p{i}' for i in range(P)]+[None]*gen_length
    events=[];cache=[]
    def event(phase,start,end,filled=()):
        nonlocal cache
        before=len(cache)
        if phase=='prefill' or phase=='commit':cache.extend(tokens[start:end]);after=len(cache)
        else:after=before # A temporary append is cropped after prediction.
        events.append({'phase':phase,'start':start,'end':end,'filled':list(filled),'cache_before':before,'temporary_cache_length':end,'cache_after':after,'tokens':tokens.copy()})
    if prefill:event('prefill',0,prefill)
    sizes=[block]*base_blocks
    if P%block:sizes=[block-P%block]+sizes;sizes[-1]=P%block
    end=P
    for size in sizes:
        start=prefill if end==P else end;end+=size
        pending=[i for i in range(start,end) if tokens[i] is None]
        quotas=[len(pending)//rounds+int(i<len(pending)%rounds) for i in range(rounds)]
        for quota in quotas:
            if not quota:continue
            # Fixed, authored priority: rightmost unknowns first. No model confidence.
            picked=sorted(pending,reverse=True)[:quota]
            for i in picked:tokens[i]=f'g{i-P}';pending.remove(i)
            event('denoise',start,end,picked)
        assert not pending
        event('commit',start,end)
    assert len(cache)==L
    denoise=sum(x['phase']=='denoise' for x in events);commit=sum(x['phase']=='commit' for x in events)
    return {'prompt_length':P,'gen_length':gen_length,'block':block,'steps':steps,'rounds_per_base_block':rounds,'events':events,'output':tokens,'prefill_calls':int(prefill>0),'denoise_calls':denoise,'commit_calls':commit,'nfe_style_count':denoise+commit,'total_calls':len(events),'measured_time':None,'neural_model_calls':0}

def make_results():
    masks=[mask_case(B,p,policy) for B in (2,4,8) for p in ('1/8','1/4','1/2','1','uniform') for policy in POLICIES]
    cache=[cache_case(P,s) for P in range(9) for s in (4,8,16)]
    entropy=lambda ps:-sum(p*math.log2(p) for p in ps if p)
    evidence={'joint_counts':{'0,0':90,'0,1':5,'1,1':5},'H_X':entropy([.95,.05]),'H_X_given_Y1':1.,'H_X_given_Y_average':.1,'candidate_threshold':.2,'candidate_counts':[1,2],'meaning':'Specific evidence can increase uncertainty even though conditional entropy decreases on average.','model_calls':0}
    return {'mask-cases.json':masks,'cache-cases.json':cache,'evidence.json':evidence}

def write_results(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    data=make_results()
    for name,obj in data.items():(out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    manifest={'schema':1,'kind':'authored_finite_mechanisms','model_calls':0,'measured_latency':False,'files':{n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in data}}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'mask_cases':45,'cache_cases':27,'files':4,'model_calls':0,'output':str(out)}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True,type=Path);args=parser.parse_args()
    print(json.dumps(write_results(args.out),ensure_ascii=False,indent=2))
