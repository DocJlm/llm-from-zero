"""Independent closed-form and state-invariant validator; does not import run.py."""
from pathlib import Path
from fractions import Fraction as F
import hashlib,json,math,sys

def verify(folder):
    folder=Path(folder)
    names={'mask-cases.json','cache-cases.json','evidence.json','manifest.json'}
    assert {p.name for p in folder.iterdir()}==names,'unexpected file list'
    load=lambda n:json.loads((folder/n).read_text(encoding='utf-8'))
    manifest=load('manifest.json')
    assert set(manifest)=={'schema','kind','model_calls','measured_latency','files'}
    assert manifest['schema']==1 and manifest['kind']=='authored_finite_mechanisms' and manifest['model_calls']==0 and manifest['measured_latency'] is False
    assert set(manifest['files'])==names-{'manifest.json'}
    for name,sha in manifest['files'].items():assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha,'file checksum'
    masks=load('mask-cases.json');assert len(masks)==45
    keys={(r['block'],r['probability'],r['policy']) for r in masks}
    assert len(keys)==45 and keys=={(b,p,s) for b in (2,4,8) for p in ('1/8','1/4','1/2','1','uniform') for s in ('raw','clipped','nonempty')}
    states_checked=0
    for row in masks:
        assert set(row)=={'block','probability','policy','states','histogram','empty','expected','position_inclusion'}
        B=row['block'];a=F(0) if row['policy']=='raw' else F(1,B)
        hist=[]
        for k in range(B+1):
            if row['probability']=='uniform':
                # Integral of binomial mass via an independent binomial-CDF identity.
                tail=sum(F(math.comb(B+1,j))*a**j*(1-a)**(B+1-j) for j in range(k+1))/F(B+1)
                atom=a*math.comb(B,k)*a**k*(1-a)**(B-k)
                mass=tail+atom
            else:
                p=max(F(row['probability']),a);mass=math.comb(B,k)*p**k*(1-p)**(B-k)
            hist.append(mass)
        if row['policy']=='nonempty':hist[1]+=hist[0];hist[0]=F(0)
        assert list(map(F,row['histogram']))==hist and sum(hist)==1
        assert F(row['empty'])==hist[0]
        expectation=sum(k*v for k,v in enumerate(hist));assert F(row['expected'])==expectation
        assert list(map(F,row['position_inclusion']))==[expectation/B]*B
        assert set(row['states'])=={format(i,f'0{B}b') for i in range(2**B)}
        for bits,prob in row['states'].items():assert F(prob)==hist[bits.count('1')]/math.comb(B,bits.count('1'));states_checked+=1
    cache=load('cache-cases.json');assert len(cache)==27
    assert {(r['prompt_length'],r['steps']) for r in cache}=={(p,s) for p in range(9) for s in (4,8,16)}
    events_checked=0
    for row in cache:
        assert set(row)=={'prompt_length','gen_length','block','steps','rounds_per_base_block','events','output','prefill_calls','denoise_calls','commit_calls','nfe_style_count','total_calls','measured_time','neural_model_calls'}
        P=row['prompt_length'];G=8;B=4;L=P+G;rounds=row['steps']//2
        assert row['gen_length']==G and row['block']==B and row['rounds_per_base_block']==rounds
        blocks=[(left,min(L,left+B)) for left in range(P//B*B,L,B)]
        expected_denoise=sum(min(rounds,end-max(start,P)) for start,end in blocks)
        assert row['denoise_calls']==expected_denoise and row['commit_calls']==len(blocks)
        assert row['prefill_calls']==int(P>=B)
        assert row['nfe_style_count']==expected_denoise+len(blocks)
        assert row['total_calls']==row['nfe_style_count']+int(P>=B)==len(row['events'])
        assert row['measured_time'] is None and row['neural_model_calls']==0
        state=[f'p{i}' for i in range(P)]+[None]*G;cached=0;fills=[];commits=[];rounds_seen={}
        for ev in row['events']:
            assert set(ev)=={'phase','start','end','filled','cache_before','temporary_cache_length','cache_after','tokens'}
            events_checked+=1;start,end=ev['start'],ev['end'];assert ev['cache_before']==cached and ev['temporary_cache_length']==end
            if ev['phase']=='prefill':
                assert not fills and cached==0 and start==0 and end==P//B*B and not ev['filled'];cached=end
            elif ev['phase']=='denoise':
                assert (start,end) in blocks and start==cached
                unknown=[i for i in range(start,end) if state[i] is None]
                n=end-max(start,P);step=rounds_seen.get(start,0);quota=n//rounds+int(step<n%rounds)
                assert ev['filled']==sorted(unknown,reverse=True)[:quota] and quota>0
                rounds_seen[start]=step+1
                for i in ev['filled']:assert i>=P and state[i] is None;state[i]=f'g{i-P}';fills.append(i)
            elif ev['phase']=='commit':
                assert (start,end) in blocks and start==cached and all(x is not None for x in state[start:end]) and not ev['filled'];cached=end;commits.append((start,end))
            else:raise AssertionError('unknown phase')
            assert ev['cache_after']==cached and ev['tokens']==state
        assert sorted(fills)==list(range(P,L)) and commits==blocks and cached==L and row['output']==state
    ev=load('evidence.json');assert ev['joint_counts']=={'0,0':90,'0,1':5,'1,1':5} and ev['candidate_threshold']==.2 and ev['candidate_counts']==[1,2] and ev['model_calls']==0
    hx=-sum(n/100*math.log2(n/100) for n in (95,5));assert abs(ev['H_X']-hx)<1e-14 and ev['H_X_given_Y1']==1 and ev['H_X_given_Y_average']==.1
    return {'status':'passed','mask_cases':45,'individual_mask_masses_checked':states_checked,'cache_cases':27,'cache_events_checked':events_checked,'model_calls':0}

if __name__=='__main__':print(json.dumps(verify(sys.argv[1]),ensure_ascii=False,indent=2))
