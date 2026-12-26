"""Read fixed figures and two adjacent versions of the evaluator as data. No upstream code execution."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import re

from systems_figure_checks_20261226 import m,cache,review,finish

HERE=Path(__file__).resolve()
PRIOR='hello-agents-context-20261226'
CHECK='3bd250aa04895fea5820bf16d215ac989c4e8aa98e572a9556c5ce77036b46f0'
FIRST='62f67a6a0c7ebab8a622aad3eca2805aa35ad9ea'
SECOND='a8150d5c5a1442d18b93acd71639557f5599105e'
PIN='3535587c4b8c570f814b1eef77b91e34621ba3bd'
RULES='training/scripts/eval/eval_rule_metrics.py'
REPORT='training/scripts/planner/eval/generate_full_report.py'
LOG='training/docs/后训练产物/04_Rerank阶段/02_DPO多候选Rerank最终选择/报告/评估记录.md'
BASE=cache.cache_root()/'.references'/'trip-evaluation-20261226'
HEADS='0916670f380532857f40d3b6222636a9f9af221ab9a394945118817e1913aeaa'


def sources():
    assert m.digest((BASE/'heads.json').read_bytes())==HEADS
    heads=m.read(BASE/'heads.json')
    tree=m.read(BASE/'tree.json')
    assert not tree['truncated'] and tree['sha']==heads[PIN]['tree']
    assert heads[SECOND]['parents']==[FIRST]
    heads[PIN]['sources']=[{k:r[k] for k in ('path','sha','size')} for r in tree['tree']
                           if r['path'] in {RULES,REPORT,LOG}]
    files={}
    for rev,head in heads.items():
        assert {d['path'] for d in head['sources']}=={RULES,REPORT,LOG}
        for d in head['sources']:
            raw=(BASE/d['sha']).read_bytes()
            assert len(raw)==d['size'] and m.blob(raw)==d['sha']
            d['sha256']=sha256(raw).hexdigest()
            files[rev,d['path']]=raw.decode().splitlines()
    assert files[FIRST,LOG]==files[SECOND,LOG]==files[PIN,LOG]
    assert files[FIRST,REPORT]==files[SECOND,REPORT]
    assert files[FIRST,RULES]!=files[SECOND,RULES]
    return heads,files


def tenths(line,skip=1):
    fields=line.strip('| ').split('|')[skip:]
    result=[]
    for field in fields:
        raw=field.replace('*','').strip().removesuffix('pp').removesuffix('%')
        assert re.fullmatch(r'[+-]?[0-9]+\.[0-9]',raw),raw
        result.append(int(raw.replace('.','')))
    return result


def rules(lines):
    text='\n'.join(lines)
    out={}
    for prefix in ('dpo_soft','dpo_soft_recomputed_budget','planner_soft'):
        label=prefix+'_keys'
        if label not in text:
            assert prefix=='planner_soft' and 'planner_soft_pass' not in text
            continue
        block,=re.findall(r'^\s*'+label+r' = \[\s*([^]]+)\]',text,re.M)
        terms=re.findall(r'"([a-z_]+)"',block)
        assert ''.join(block.split())==''.join('"'+x+'",' for x in terms)
        pattern='metrics["'+prefix+'_pass"] = metrics["sft_hard_pass"] and all(metrics.get(key) for key in '+label+')'
        assert ''.join(pattern.split()) in ''.join(text.split())
        out[prefix]=terms
    assert 'if key in row.get("metrics", {})' in text
    assert '"total": len(values)' in text
    return out


def compare(files,document):
    one,two,current=[rules(files[r,RULES]) for r in [FIRST,SECOND,PIN]]
    assert one.keys()=={'dpo_soft','dpo_soft_recomputed_budget'}
    assert two==current and all(two[k]==one[k] for k in one)
    assert 'dpo_soft_pass' in files[FIRST,REPORT][44]
    assert 'dpo_soft_recomputed_budget_pass' in files[FIRST,REPORT][45]
    r='dpo_soft_recomputed_budget'
    p='planner_soft'
    assert set(two[p])-set(two[r])=={'meal_cost_scale_ok','recomputed_budget_user_constraint_ok'}
    assert set(two[r])<set(two[p])
    bits=sorted({key for keys in two.values() for key in keys}|{'sft_hard_pass'})
    counts={'legacy_only':0,'recomputed_only_vs_legacy':0,'new_only':0,'recomputed_only_vs_new':0}
    for values in product((False,True),repeat=len(bits)):
        flags=dict(zip(bits,values,strict=True))
        def passes(key):
            return flags['sft_hard_pass'] and all(flags[t] for t in two[key])
        counts['legacy_only']+=passes('dpo_soft') and not passes(r)
        counts['recomputed_only_vs_legacy']+=passes(r) and not passes('dpo_soft')
        counts['new_only']+=passes(p) and not passes(r)
        counts['recomputed_only_vs_new']+=passes(r) and not passes(p)
    assert len(bits)==7 and counts['new_only']==0 and all(v>0 for k,v in counts.items() if k!='new_only')
    lines=files[FIRST,LOG]
    assert '200' in lines[15] and '300' in lines[15]
    combined=[tenths(lines[i-1]) for i in range(24,29)]
    assert all(left-right==delta for left,right,delta in combined)
    standard=[tenths(lines[i-1],2) for i in (34,35)]
    hard=[tenths(lines[i-1],2) for i in (36,37)]
    weights=[]
    for i in (0,1):
        # Conditional arithmetic for the first checkpoint only. The report does not include row identities.
        a,b=standard[i][0],hard[i][0]
        assert (a*200)%1000==(b*300)%1000==0
        num=(a*200+b*300)//1000
        assert num*1000==combined[i+1][0]*500
        weights.append(dict(standard=a*200//1000,hard=b*300//1000,combined=num))
    assert [r['combined'] for r in weights]==[403,341]
    assert tenths(document[374])==[x[0] for x in combined[:3]]==[994,806,682]
    assert tenths(document[397])==[x[0] for x in combined]==[994,806,682,860,734]
    assert tenths(document[396])==[988,787,766,855,824]
    full=[tenths(document[j-1]) for j in range(242,249)]
    assert full==[[944,958,-14],[480,447,33],[338,307,31],[826,764,62],[678,669,9],[680,723,-43],[888,916,-28]]
    assert all(a-b==d for a,b,d in full)
    assert tenths(document[295])[:3]==[982,662,592]
    # Different denominators can invalidate the rate comparison even for nested passes.
    sample=[{'broad':True,'narrow':True},{'broad':False}]
    observed={k:[sum(row.get(k,False) for row in sample),sum(k in row for row in sample)]
              for k in ('broad','narrow')}
    assert observed=={'broad':[1,2],'narrow':[1,1]}
    return dict(before=one,after=two,independent_bits=bits,combinations=2**len(bits),counts=counts,
                tenths_of_percentage_point=combined,conditional_counts=weights,full_tune_vs_lora=full,
                synthetic_missing_field=observed)


def main():
    with cache.detached():
        c,result=review(HERE,PRIOR,CHECK,range(2316,2347))
        ref=c.media[2332]
        document=c.document(ref['repository'],ref['source_references'][0]['path']).decode().splitlines()
    assert len(result['images'])==31 and len(c.used)==2 and all(r['prior']=='full_text_read' for r in c.used.values())
    heads,files=sources()
    assert sum([8,15,10,7,15,5])==60 and 15+25==40 and 175+699+872==1746
    result.update(upstream='nameless0120/helloagents-trip-planner',heads=heads,
                  examined=compare(files,document),training_executed=False,external_model_calls=0)
    finish(HERE,c,result)


if __name__=='__main__':
    main()
