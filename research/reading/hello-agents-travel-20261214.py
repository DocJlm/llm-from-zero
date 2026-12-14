"""Separate a reported aggregate from the exact, revision-specific boolean implications."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from typing import Any
import json
import re
import textwrap
import xml.etree.ElementTree as ET

import hello_agents_sources as refs
import systems_detached_media as cache
import systems_media_evidence as media
from systems_mixed_batch import MixedBatch

PRIOR = '8efb7f0ff8c3f7d00c77f1ba3ea8516684f6818e6587b1f8e0d7215d7f41a700'
DIR = cache.cache_root()/'.references'/Path(__file__).stem
REPO = 'nameless0120/helloagents-trip-planner'
REV = '3535587c4b8c570f814b1eef77b91e34621ba3bd'
TREE = '4284673703668803784fcf19b2254c7e90a640811cdb1d9f7055a8a3ce1a1039'
SCORE = 'training/scripts/eval/eval_rule_metrics.py'
UTIL = 'training/scripts/eval/eval_utils.py'
DOCS = 'training/docs/后训练产物/04_Rerank阶段/02_DPO多候选Rerank最终选择/报告/'


def snapshot(c):
    tree = media.read(DIR/'tree.json')
    assert media.digest((DIR/'tree.json').read_bytes())==TREE
    assert tree['sha']==REV and not tree['truncated']
    files = {e['path']:e for e in tree['tree'] if e['type']=='blob'}
    assert len(files)==560
    names = ['README.md',SCORE,UTIL,DOCS+'评估记录.md',DOCS+'实验记录卡.md']
    names += ['training/data/planner/'+k+'/'+s for k in ['eval','eval_hard']
              for s in ['requests.jsonl','summary.json']]
    data,records = {},[]
    for path in names:
        raw = (DIR/path).read_bytes()
        assert len(raw)==files[path]['size'] and media.blob(raw)==files[path]['sha']
        records.append(dict(path=path,blob=media.blob(raw),sha256=media.digest(raw)))
        data[path] = raw.decode('utf-8')
    related = []
    for i in range(2332,2347):
        row = c.media[i]
        path = 'training/docs/教程/images/旅行助手后训练实战/'+Path(row['path']).name
        assert files[path]['sha']==row['blob_sha']
        related.append(dict(row=i,path=path,blob=row['blob_sha']))
    return data,dict(repo=REPO,commit=REV,tree_sha256=TREE,checks=records,shared=related)


def splits(data):
    fields = ['request_id','control_spec','request_source','date_bucket']
    evidence = {}
    seen = [set(),set(),set()]
    for group,n in [('eval',200),('eval_hard',300)]:
        prefix = 'training/data/planner/'+group+'/'
        meta = json.loads(data[prefix+'summary.json'])
        requests = [json.loads(s) for s in data[prefix+'requests.jsonl'].splitlines()]
        assert len(requests)==meta['count']==n and meta['failed']==0
        ids = {q['request_id'] for q in requests}
        assert len(ids)==n and not seen[0]&ids
        seen[0].update(ids)
        result = []
        for i,excluded in enumerate([fields[:1],fields],1):
            groups = defaultdict(list)
            for j,q in enumerate(requests,1):
                key = json.dumps({k:v for k,v in q.items() if k not in excluded},sort_keys=True)
                groups[key].append(j)
            assert not seen[i].intersection(groups)
            seen[i].update(groups)
            duplicate = [v for v in groups.values() if len(v)>1]
            result.append(dict(excluded=excluded,unique=len(groups),duplicate_lines=duplicate))
        assert [r['unique'] for r in result]==([200,200] if n==200 else [298,297])
        evidence[group] = dict(count=n,keys=result)
    return evidence


def logic(data):
    assert media.digest(data[SCORE].encode())=='7c9407148d9d2b511872378a7c3e60698d938f7498eb6b9cf36612e779590a63'
    assert media.digest(data[UTIL].encode())=='192e8fe53c2ce96e9bb113426819dd60a61d9fe3a23e95f01fa2746faefde48d'
    lines = data[SCORE].splitlines()
    env = dict(Any=Any,Counter=Counter)
    exec(textwrap.dedent('\n'.join(lines[409:421])),env)
    # No model or dependency imports. Only operations on synthetic boolean rows.
    combine = compile(textwrap.dedent('\n'.join(lines[437:441])),'score-438-441','exec')
    exec('\n'.join(data[UTIL].splitlines()[149:174]),env)
    exec('\n'.join(lines[892:951]),env)
    planner = 'planner_soft_pass'
    budget = 'dpo_soft_recomputed_budget_pass'
    fit = 'recomputed_budget_fit_ok'
    flags = ['sft_hard_pass']+env['planner_soft_keys']
    assert len(set(flags))==len(flags)==6 and fit in env['dpo_soft_recomputed_budget_keys']
    rows = []
    for state in product([False,True],repeat=len(flags)):
        env['metrics'] = m = dict(zip(flags,state))
        exec(combine,env)
        assert m[planner]<=m[budget]<=m[fit]
        rows.append(dict(metrics=m))
    summary = env['summarize_results'](rows)['boolean_metrics']
    assert [summary[k]['pass'] for k in [planner,budget,fit]]==[1,4,32]
    # Stress the summarizer with deliberately incomplete rows, not actual evaluation results.
    stress = [rows[-1],dict(metrics={budget:False,fit:False}),dict(metrics={fit:False})]
    partial = env['summarize_results'](stress)['boolean_metrics']
    assert [partial[k]['total'] for k in [planner,budget,fit]]==[1,2,3]
    return dict(flags=flags,cases=len(rows),fixed={k:summary[k] for k in [planner,budget,fit]},
                incomplete={k:partial[k] for k in [planner,budget,fit]})


def arithmetic(data,lesson):
    details = data[DOCS+'评估记录.md']
    assert '旧 ' in details and 't02' in details
    def percentages(line):
        return [int(a+b) for a,b in re.findall(r'(\d+)\.(\d)%',line)]
    # Units are tenths of a percentage point, no binary float rounding.
    pairs = [percentages(line) for line in details.splitlines()[23:28]]
    assert pairs==[[994,982],[806,790],[682,654],[860,856],[734,710]]
    assert all(percentages(data[DOCS+'实验记录卡.md'].splitlines()[i])==v for i,v in zip([22,23,24],pairs[:3]))
    standard,hard = [percentages(details.splitlines()[j])[0] for j in (33,35)]
    assert (standard,hard)==(860,770) and (2*standard+3*hard)==5*pairs[1][0]
    assert all(budget<fit<planner for planner,budget,fit in zip(pairs[1],pairs[2],pairs[4]))
    common = [[v//2 for v in pair] for pair in pairs]
    assert all(v%2==0 for pair in pairs for v in pair)
    rows = lesson.splitlines()
    assert percentages(rows[397])==[pair[0] for pair in pairs]
    full = [percentages(row) for row in rows[241:248]]
    deltas = [a-b for a,b in full]
    assert deltas==[-14,33,31,62,9,-43,-28]
    assert 'expected_total_meals=1928, reported_total_meals=1748' in lesson
    assert 240+2600+1748+400==4988 and 240+2600+1928+400==5168
    return dict(reported_tenths=pairs,if_common_denominator_500=common,
                planner_minus_recomputed_if_500=[a-b for a,b in zip(common[1],common[2])],
                full_minus_lora_tenths=deltas,declared=5088,listed=4988,recomputed=5168)


def main():
    b = MixedBatch(__file__,'hello-agents-community-20261214',PRIOR,set(range(2316,2347))-{2317},
                   [2317],'extra',refs.REPO)
    data,origin = snapshot(b.corpus)
    lesson = b.document(r'Extra-Chapter/Extra12-旅行助手后训练实战\.md')
    assert REPO in lesson
    assert sum([8,15,10,7,15,5])==60 and 15+25==40 and 175+699+872==1746
    evidence = dict(origin=origin,splits=splits(data),logic=logic(data),numbers=arithmetic(data,lesson),
                    helpers={m.__name__:refs.provenance(m) for m in [cache,refs]})
    def inspect(i,raw):
        doc = ET.fromstring(raw)
        shapes = Counter(x.tag.split('}')[-1] for x in doc.iter())
        assert i==2317 and shapes['path']==61 and shapes['rect']==22
        return dict(viewBox=doc.get('viewBox'),shapes=shapes)
    b.finish_mixed(inspect,evidence,expected_unique=31)


if __name__=='__main__':
    with cache.detached(),refs.linked():
        main()
