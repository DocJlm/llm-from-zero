"""Match 1311 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='be33655621a3cb3f1098f4eae2c2c7627202af96'
STEM='research/first-edition-review/part13k-goals-20261230'
TESTS=["tests/benchmark-rounds.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('inference-experiments/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part13-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['manifest']==sha(files['research/first-edition-review/part13-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    from io import BytesIO
    from zipfile import ZipFile
    from statistics import median,quantiles
    assert replay['cpu']==lab['extra'] and lab['unreviewed_rate'] is None
    assert lab['printed'][0]==['dfd38d34eb64 49a9eb354ff4 False','True']
    assert len(lab['sources'])==11 and lab['cache']==[[69,14,75],[69,68,98],[69,68,64],[69,68,57]]
    rows=lab['rounds']
    with ZipFile(BytesIO(files[lab['extra']['path']])) as cpu:
        def read(k):return json.loads(cpu.read('inference-cpu-record/'+k+'.json'))
        old=read('summary')
        assert old['planned_attempts']==old['protocol_completed']==24 and not old['grade_errors']
        assert [r['condition'] for r in old['rounds']]==list('ABBA')
        for i,r in enumerate(old['rounds']):
            items=[t for t in old['tasks'] if t['round_id']==r['id']]
            assert len(items)==6 and all(t['inner_state']=='completed_stop' for t in items)
            assert rows[i]==dict(seconds=r['duration_seconds'],passed=[t['question_id'] for t in items if t['quality_pass']],
                                 first=[t['timings']['client_first_content_seconds'] for t in items],
                                 elapsed=[t['timings']['client_elapsed_seconds'] for t in items])
            assert math.isclose(lab['areas'][i],sum(t['timings']['queue_seconds'] for t in items))
            usage=read('attempt/'+items[0]['path']+'/client/result')['usage']
            assert lab['cache'][i]==[usage['prompt_tokens'],usage['prompt_tokens_details']['cached_tokens'],usage['completion_tokens']]
    assert len(site['links'])==4 and len(site['states'])==56
    page=files[next(iter(lab['pages']))].decode()
    assert '\n'.join(lab['printed'][1]) in page
    seen=set()
    def sec(x):return f'{x:.3f} 秒'
    for w,px,n,k,*data in site['states']:
        assert n==1311
        if k=='exercise':assert data==[px==17]
        elif k=='command':
            idx,cmd=data
            assert idx==0 and cmd in page and 'gpu-samples.stderr' in cmd and 'MEMORY,UTILIZATION' in cmd
        else:
            j,field=k.split('-')
            j=int(j)
            g=[rows[x] for x in [[0],[1],[2],[3],[0,3],[1,2]][j]]
            samples=sorted(t for r in g for t in r[field])
            m=len(samples)
            seconds=sum(r['seconds'] for r in g)
            passed=sum(len(r['passed']) for r in g)
            p95=quantiles(samples,n=100,method='inclusive')[94]
            pos=1+(m-1)*.95
            assert lab['cases'][k]==dict(n=m,passed=passed,seconds=seconds,rate=passed/seconds,p50=median(samples),
                                         p95=p95,left=samples[-2],right=samples[-1],position=pos)
            assert data==[[['R01','R02','R03','R04','A 两轮','B 两轮'][j],{'first':'首段内容','elapsed':'请求结束'}[field],
                f'{m} 条',sec(median(samples)),f'p95 排在第 {pos:.2f} 位',f'第 {m-1} 位 '+sec(samples[-2]),
                f'第 {m} 位 '+sec(samples[-1]),sec(p95),sec(seconds),f'{passed} / {m}',f'{passed/seconds:.3f} 个']]
        seen.add((w,px,k))
    assert len(seen)==56


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1311],TESTS,check)
