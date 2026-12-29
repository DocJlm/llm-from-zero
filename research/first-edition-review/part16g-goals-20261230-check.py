"""Match 1607 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='e5b8991f3c43f6e3e6d7397fa544db3155fb28ab'
STEM='research/first-edition-review/part16g-goals-20261230'
TESTS=["tests/generation-limits.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    prefix='research/first-edition-review/part16-'
    name=prefix+'instruction-replay-20261230'
    cpu=json.loads(files[name+'.json'])
    assert lab['cpu']==sha(files[name+'.json']) and cpu['driver']==sha(files[name+'.py'])
    assert cpu['released'] and cpu['archive']==lab['archive'] and not cpu['pretrained_forward']
    assert all(sha(z.read('instruction-evidence/'+k))==v for k,v in lab['sources'].items())
    assert len(lab['assets'])==31 and all(sha(files[k])==v for k,v in lab['assets'].items())
    raw=json.loads(files['docs/.vitepress/theme/data/visual-evidence-examples.json'])
    ids=json.loads(files['docs/.vitepress/theme/data/visual-output-ids.json'])
    assert lab['cases']==dict(raw,token_ids=ids) and len(ids)==90
    from part11_proof import git
    assert len(lab['external'])==2 and all(sha(git(lab['pin'],k))==v for k,v in lab['external'].items())
    scores=json.loads(files[prefix+'instruction-record/lesson-observations.json'])['evidence']
    assert scores==lab['scores']
    assert lab['relations']==dict(invariant=32,insufficient_evidence=26,answer_change=14)
    assert lab['verified']==dict(low=90,medium=3,high=3,appearances=81)
    assert lab['totals']==dict(both=43,extended=14,capped=33) and lab['authored']['A06']==[85,13,61]
    assert lab['choices']==dict(original=15,gray=22,always_yes=27,changed=7,total=52)
    rows={r['id']:r for r in scores['rows']}
    seen=set()
    def frac(x,n):return f'{x} / {n} · {x/n*100:.1f}%' if n else f'未定义（{x}/{n}）'
    for width,px,n,key,*args in site['states']:
        assert n==1607
        tag=args[0]
        if key=='exercise':assert args==[px==17]
        elif key=='command':
            assert tag==0 and args[1] in files[next(iter(lab['pages']))].decode()
        elif key=='contrast':
            e,=[e for e in raw['edges'] if e['changed']==tag]
            assert args[1:]==[raw['records'][e['base']]['gold'],raw['records'][tag]['gold'],e['expected_relation']]
        elif key=='witness':assert args[1]==next(w['answers'] for w in raw['witnesses'] if w['family']==tag)
        elif key=='caption':
            sample=next(c['rows'] for c in raw['caption'] if c['id']==tag)
            assert args[1]==frac(sum(len(r['unsupported']) for r in sample),sum(len(r['mentions']) for r in sample))
            assert args[2]==frac(sum(bool(r['unsupported']) for r in sample),len(sample))
        elif key=='legacy':assert args[1]==next(q['actual'] for q in raw['legacy_parser'] if q['id']==tag)
        elif key=='finite':
            a=next(q['expected'] for q in raw['finite_parser_cases'] if q['id']==tag)
            assert args[1].split()[0]==('invalid' if a is None else str(a))
        elif key=='binary':
            i,x,y=args[1:]
            assert x.startswith(str({'yes':i,'no':8-i,'unknown':0}[tag])+' / 8') and y.startswith('0 / 8' if tag=='unknown' else '8 / 8')
            tag+=str(i)
        elif key=='judge':
            j=next(j for j in raw['judges'] if j['id']==tag)
            assert args[1]==['是' if j[k] else '否' for k in ('short','reason','region')]
        elif key=='identity':assert args[1]==dict(bytes='I04',pixel='I09',swap='I05')[tag]
        elif key=='batch':
            assert tag==raw['processor']['batch']['width'] and args[1]==[r['padding'] for r in raw['processor']['batch']['rows']]
        elif key=='geometry':
            proc=raw['processor']
            budget,dims=args[1:]
            count=proc['selected'][tag]['rows'][0]['input_tokens'] if budget=='low' else next(row['input_tokens'] for row in proc['checks']['I02']['encodings'] if row['id']==tag and row['budget']==budget)
            assert list(map(int,dims))==[proc['budgets'][budget]['visual_tokens'],count]
            tag+=budget
        elif key=='group':
            fixture=next(s for s in raw['scores'] if s['id']==tag)
            assert args[2]==next(g['success'] for g in fixture['groups'] if g['id']==args[1])
            tag+=args[1]
        elif key=='jump':
            assert args[2]==[43,14,33][tag]
            short,long=[ids[args[1]][k] for k in ('16','64')]
            assert tag==(0 if short[-1]==49279 else 1 if long[-1]==49279 else 2)
        elif key=='limits':
            seq=ids[tag]
            assert seq['16']==seq['64'][:args[1]] and len(seq['64'])==args[1]+args[2]
            choices=rows[tag].get('choices')
            assert args[3]==([choices[k]['choice'] for k in ['original','gray']] if choices else [])
        else:raise ValueError(key)
        seen.add((width,px,key,tag))
    assert len(seen)==len(site['states'])==1456


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1607],TESTS,check)
