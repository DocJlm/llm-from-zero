"""Audit whether shuffled outputs in the GPT exercise still describe a different valid task."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import permutations
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[2]
ARCHIVE=ROOT/'docs/public/labs/gpt-protocols/gpt-protocols.zip'
BASE='labs/29-gpt-early/mod7/'
CANDIDATES=[(a,b) for a in range(1,7) for b in range(7)]


def solve(pairs):
    return [(a,b) for a,b in CANDIDATES if all((a*x+b)%7==y for x,y in pairs)]


def extract(tmp):
    with ZipFile(ARCHIVE) as z:
        assert z.testzip() is None
        members=[p for p in z.namelist() if p.startswith('gpt-protocols/'+BASE)]
        assert len(set(members))==len(members)==25
        for entry in members:
            path=entry.removeprefix('gpt-protocols/')
            assert (tmp/path).resolve().is_relative_to(tmp)
            raw=z.read(entry)
            assert raw==(ROOT/path).read_bytes(),path
            (tmp/path).parent.mkdir(exist_ok=True,parents=True)
            (tmp/path).write_bytes(raw)
    logs={}
    for name in ('check_plan.py','review.py'):
        r=subprocess.run([sys.executable,'-B','-S','-X','utf8',BASE+name],capture_output=True,
                         timeout=45,check=True,cwd=tmp)
        logs[name]=dict(exit=r.returncode,stdout_sha256=sha256(r.stdout).hexdigest())
    return logs


def inspect(tmp):
    path=tmp/BASE
    plan=json.loads((path/'frozen/plan.json').read_bytes())
    split={tuple(p):s for s in ('train','validation','test') for p in plan[s]}
    assert set(split)==set(CANDIDATES)
    group=defaultdict(Counter)
    alt,probes={},{}
    for seed in [11,23,37,53,71]:
        sets=defaultdict(dict)
        for mode,k,s,a,b,q,raw,y,logits in json.loads((path/f'reference/{seed}/scores.json').read_bytes()):
            if s!='test' or k not in (2,4):
                continue
            assert split[a,b]=='test' and (a*q+b)%7==y
            assert len(raw)==2*k+1 and raw[-1]==q and len(logits)==7 and all(map(math.isfinite,logits))
            assert logits.count(max(logits))==1
            pred=logits.index(max(logits))
            pairs=list(zip(raw[0:-1:2],[v-7 for v in raw[1:-1:2]]))
            assert q not in dict(pairs) and len(dict(pairs))==k
            assert all(0<=x<7 and 0<=t<7 for x,t in pairs)
            assert mode not in sets[k,a,b,q]
            sets[k,a,b,q][mode]=(pairs,pred)
        assert len(sets)==84
        for (k,a,b,q),rows in sets.items():
            groupk=group[str(k)]
            clean,pred=rows['clean']
            reverse,rev=rows['reverse']
            rotated,moved=rows['rotate_y']
            assert reverse==clean[::-1] and solve(clean)==[(a,b)]==solve(reverse)
            assert rotated==[(x,clean[(j+1)%k][1]) for j,(x,_) in enumerate(clean)]
            assert all(c[1]!=r[1] for c,r in zip(clean,rotated))
            candidates=solve(rotated)
            target=(a*q+b)%7
            for mode,answer in [('clean',pred),('reverse',rev),('rotate_y',moved)]:
                groupk[mode+'_hits']+=answer==target
                groupk[mode+'_changed']+=answer!=pred
                groupk[mode+'_excluded_shown']+=answer not in {y for _,y in clean}
            groupk['n']+=1
            groupk['consistent_after_rotation']+=bool(candidates)
            if k==2:
                (x1,y1),(x2,y2)=clean
                rule=((-a)%7,(b+a*(x1+x2))%7)
                assert candidates==[rule]
                guess=(q*rule[0]+rule[1])%7
                assert (guess==target)==((2*q-x1-x2)%7==0)
                category=('shared_hit' if moved==target else 'shared_miss') if guess==target else (
                    'original_only' if moved==target else 'alternative_only' if moved==guess else 'neither')
                groupk[category]+=1
                alt[a,b,q]=dict(task=[a,b],query=q,other=rule,bucket=split[rule],target=target,alternative=guess)
                probes.setdefault((a,b,q),[]).append(moved)
            else:
                assert not candidates
    assert group['4']['clean_hits']==60 and group['4']['reverse_hits']==group['4']['rotate_y_hits']==52
    assert group['4']['reverse_changed']==40 and group['4']['rotate_y_changed']==34
    assert len(alt)==42
    assert {r['query'] for r in alt.values() if r['target']==r['alternative']}=={6}
    assert sum(group['2'][k] for k in ('shared_hit','shared_miss','original_only','alternative_only','neither'))==210
    distinct={s:len({r['other'] for r in alt.values() if r['bucket']==s}) for s in ('train','validation','test')}
    # Independent exhaustive normalized test. Original task is the identity.
    exhaustive={}
    for k in (2,4):
        shapes=Counter()
        for xs in permutations(range(7),k):
            pairs=list(zip(xs,xs[1:]+xs[:1]))
            matches=solve(pairs)
            shapes[str(len(matches))]+=1
        exhaustive[str(k)]=dict(shapes)
    assert exhaustive=={'2':{'1':42},'4':{'0':840}}
    return dict(nonnormalized_scores='Unique argmax of each saved set of seven logits. Targets remain the original query answers.',
                partitions=Counter(r['bucket'] for r in alt.values()),distinct_alternatives=distinct,counts=group,
                distinct_input_sequences_on_identity=exhaustive,
                probes=[dict(**r,predictions=probes[key]) for key,r in alt.items()])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    with TemporaryDirectory() as work:
        tmp=Path(work).resolve()
        logs=extract(tmp)
        data=inspect(tmp)
    data.update(archive=sha256(ARCHIVE.read_bytes()).hexdigest(),checker=sha256(Path(__file__).read_bytes()).hexdigest(),
                commands=logs,python=sys.version.split()[0],seeds=[11,23,37,53,71])
    Path(__file__).with_suffix('.json').write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode())
    print(data['partitions'],data['counts'])
