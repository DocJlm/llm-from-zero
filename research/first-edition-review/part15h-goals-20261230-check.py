"""Match 1508 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='8615691e4fd509f706f7c8a903676e257ed8d8ec'
STEM='research/first-edition-review/part15h-goals-20261230'
TESTS=["tests/fusion-path.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    stem='research/first-edition-review/part15-ranking-replay-20261230'
    receipt=files[stem+'-90.json']
    assert sha(receipt)==lab['cpu']
    cpu=json.loads(receipt)
    assert cpu['driver']==sha(files[stem+'.py']) and cpu['archive']==lab['archive'] and cpu['released'] and cpu['offline']
    assert cpu['previous']==sha(files['research/first-edition-review/part15-reader-check.json'])
    assert len(cpu['tests'])==7 and cpu['lab']==90 and len(site['links'])==2
    assert all(sha(z.read('application-retrieval/'+k))==v for k,v in lab['sources'].items())
    assert cpu['counts']==dict(requests=35,upstream=191) and cpu['artifacts']==316
    assert cpu['stats']==dict(forward_batches=24,scored_pairs=71,cache_hits=75)
    assert lab['statuses']==dict(ok=27,no_candidates=5,rejected=3) and lab['truncated']==5
    assert lab['pair_uses']==140 and lab['diagnostics']==6 and len(lab['losses'])==4
    assert lab['scores']==json.loads(files['docs/.vitepress/theme/data/fusion-path.json'])
    assert len(lab['cases'])==8
    main=lab['scores']['questions']['Q01']['budgets']['main']
    assert main['hits'][3]['id']=='T01' and main['final']==['T05','T06','T03']
    seen=set()
    for w,px,n,key,*args in site['states']:
        assert n==1508
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            i,text=args
            assert text in files[next(iter(lab['pages']))].decode()
            if i in (0,2):assert sha((text+'\n').encode())==lab['snippets'][i//2]
            key+=str(i)
        elif key=='sums':
            i,rows=args
            assert rows==lab['cases'][i]
            for doc,parts,total in rows:assert sum(F(v) for v in parts)==F(total)
            key+=i
        else:
            name,doc,score,visible=args
            budget=lab['scores']['questions'][key]['budgets'][name]
            parts=[F(1,61+v.index(doc)) for v in budget['routes'].values() if doc in v]
            assert score==(str(sum(parts)) if parts else '未计分')
            def rank(ids):return str(ids.index(doc)+1) if doc in ids else '—'
            assert visible[0:2]==[rank(budget['routes'][k]) for k in ('lexical','dense')]
            assert visible[2:4]==[rank(budget['pool'])]*2
            assert visible[4]==rank([r['id'] for r in budget['hits']]) and visible[5]==rank(budget['final'])
            key+=name+doc
        seen.add((w,px,key))
    assert len(seen)==len(site['states'])==408


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1508],TESTS,check)
