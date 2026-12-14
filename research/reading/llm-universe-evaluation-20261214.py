"""Exact finite selection example plus the original document-split fixture."""
from collections import Counter
from fractions import Fraction
from itertools import product
from math import comb
from pathlib import Path
import sys

import systems_detached_media as cache
from systems_media_evidence import ROOT, digest, rows, D
from systems_image_batch import ImageBatch

sys.path.insert(0,str(ROOT/'labs/10-evaluation'))
import split_grid
import evaluation

REPO = 'datawhalechina/llm-universe'
PRIOR = '26d80af57fff9047b3af5c9ee21b86b6d49f7fc63a9c0117e04442d545d4eddb'


def choose(n, count):
    # Uniform binary success vectors for independent candidates on n items.
    total = (2**n)**count
    below = 0
    dist = []
    for successes in range(n+1):
        new = below+comb(n,successes)
        dist.append(new**count-below**count)
        below = new
    assert sum(dist)==total
    mean = Fraction(sum(i*m for i,m in enumerate(dist)),n*total)
    assert dist[-1]==total-(2**n-1)**count
    return dict(items=n,candidates=count,counts=dist,selected_mean=str(mean),
                display_percent=round(float(mean)*100,3),
                perfect_percent=round(100*dist[-1]/total,3))


def independent():
    patterns = list(product([0,1],repeat=4))
    trials = Counter()
    fixed = Counter()
    for a,b in product(patterns,repeat=2):
        pick = int(sum(b)>sum(a))
        trials[sum((a,b)[pick])]+=1
        for c,d in product(patterns,repeat=2):
            fixed[sum((c,d)[pick])]+=1
    assert [trials[i] for i in range(5)]==choose(4,2)['counts']
    assert [fixed[i] for i in range(5)]==[comb(4,i)*4096 for i in range(5)]
    assert sum(i*v for i,v in fixed.items())==2*65536
    return dict(validation_pairs=sum(trials.values()),full_pairs=sum(fixed.values()),
                fresh_counts=[fixed[i] for i in range(5)],mean=.5)


def splits():
    records = list(split_grid.cases())
    assert len(records)==70 and sum(len(r['checks']) for r in records)==280
    assert all(set(r['train']).isdisjoint(c['id'] for c in r['checks']) for r in records)
    assert all((c['id'][0] in r['shared'])==c['lookup'] for r in records for c in r['checks'])
    groups = split_grid.summary(records)
    assert groups==Counter({(0,0):2,(0,2):4,(2,2):40,(2,4):8,(4,4):16})
    return [dict(overlap=k,correct=s,partitions=v) for (k,s),v in sorted(groups.items())]


if __name__=='__main__':
    with cache.detached():
        reps = [1304,1305,1306,1317,1318,1319,1320,1321,1322,1323,1324,1325,1326,1328,1329,1330,1331,1332,1333,1334,1335,1338,1339,1341,1343,1349,1350,1351]
        table = dict(enumerate(rows(D/'systems-corpus-media-audit.jsonl'),1))
        keys = {table[i]['blob_sha'] for i in reps}
        expected = [i for i,r in table.items() if r['blob_sha'] in keys and
                    r['repository']==REPO and r['reading_status']=='unrecorded']
        assert len(expected)==66 and sum(bool(table[i].get('source_references')) for i in expected)==34
        batch = ImageBatch(__file__,'llm-universe-loss-20261214',PRIOR,expected,repo=REPO)
        for pattern in [r'docs/C1/C1\.md',r'notebook/C1 .*/C1\.md']:
            src = batch.document(pattern).splitlines()
            assert '在测试集上调优模型' in src[477] and '验证集' in src[478]
        data = dict(exact=[choose(4,k) for k in [1,2,4,8,16]],fresh=independent(),
                    documents=splits(),model_calls=0,
                    helpers={Path(m.__file__).name:digest(Path(m.__file__).read_bytes())
                             for m in [split_grid,evaluation,cache]})
        batch.finish(data,expected_unique=28)
