"""Replay the reader commands, then reconstruct both conditions from raw timings and grades."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median,quantiles
from math import isclose
import sys,json,re,shlex
from part11_proof import ROOT,digest,save,sha,read,run

PAGE='docs/zh-cn/course/13-inference-deployment/benchmark.md'
SELF=Path(__file__).resolve()
reader=import_module('part13-reader-replay-20261230')


def measure(group,metric):
    sample=sorted(x for row in group for x in row[metric])
    n=len(sample)
    p95=quantiles(sample,n=100,method='inclusive')[94]
    seconds=sum(row['seconds'] for row in group)
    passed=sum(len(row['passed']) for row in group)
    return dict(n=n,passed=passed,seconds=seconds,rate=passed/seconds,p50=median(sample),p95=p95,
                left=sample[-2],right=sample[-1],position=1+(n-1)*.95)


def main():
    archive,files=reader.bundle(reader.BOOK)
    extra,record=reader.bundle(reader.CPU)
    folder='labs/81-inference-benchmark/'
    sources={k:sha(b) for k,b in files.items() if k.startswith((folder,'labs/80-model-service/'))}
    page=(ROOT/PAGE).read_text('utf8')
    lines=re.findall(r'^\x60{3}python\n(.*?)^\x60{3}$',page,re.M|re.S)
    assert len(lines)==2
    command,=re.findall(r'^python (inference-experiments/.*summary\.py .*)$',page,re.M)
    with TemporaryDirectory(prefix='benchmark-replay-') as tmp:
        root=Path(tmp)
        for bag,source in [(reader.CPU,record),(reader.BOOK,{k:files[k] for k in sources})]:
            for k,b in source.items():
                p=root/bag/k
                p.parent.mkdir(exist_ok=True,parents=True)
                p.write_bytes(b)
        run(root,*shlex.split(command))
        report=read(root/'my-cpu-summary.json')
        old=json.loads(record['summary.json'])
        assert Path(report['attempt'])==root/reader.CPU/old['attempt']
        assert {k:v for k,v in report.items() if k not in ('attempt','created_utc')}=={k:v for k,v in old.items() if k not in ('attempt','created_utc')}
        printed=[run(root,'-c',src).splitlines() for src in lines]
        assert printed[0]==['dfd38d34eb64 49a9eb354ff4 False','True']
        assert '\n'.join(printed[1]) in page
        sys.path.insert(0,str(root/reader.BOOK/folder))
        from summary import r7,summarize
        assert r7([],0.95) is None and r7([2],.5)==2
        for x,ans in [([.4,.5,.6,.8,1,2],[.7,1.75]),([.3,.5,.5,.7,1.1,3.1],[.6,2.6])]:
            assert all(isclose(r7(x,p),a) for p,a in zip([.5,.95],ans))
        target=root/reader.CPU/'attempt'
        changed=read(target/'grades.json')
        changed['rows'][0].update(review_state='unreviewed',criteria=[None]*3,quality_pass=None,reason='',reviewer='',reviewed_utc=None)
        (target/'grades.json').write_text(json.dumps(changed),'utf8')
        first=summarize(target)['rounds'][0]
        assert first['protocol_completed']==6 and first['grade_counts']['unreviewed']==1
        assert first['effective_requests_per_second_final'] is None and not first['effective_final_ready']
    assert not root.exists()
    def load(k):return json.loads(record['attempt/'+k+'.json'])
    plan=load('plan')
    unknown=[k.replace('\\','/') for k,v in plan['sources'].items() if v['sha256']!=sources[k.replace('\\','/')]]
    assert len(plan['sources'])==5 and unknown==['labs/80-model-service/client.py']
    assert not plan['warmup_requests'] and not plan['automatic_retries']
    grades={row['task_id']:row for row in load('grades')['rows']}
    assert len(grades)==len(old['tasks'])==old['protocol_completed']==old['planned_attempts']==24
    questions=load('cases')['cases']
    assert all(q['question'] in page for q in questions)
    rounds=[]
    inputs={}
    cache=[]
    totals=[]
    for r in old['rounds']:
        base=r['path']+'/'
        seconds=load(base+'round-finish')['duration_seconds']
        assert seconds==r['duration_seconds']
        group=dict(seconds=seconds,passed=[],first=[],elapsed=[])
        cuts=[]
        for i,q in enumerate(questions):
            qid=q['id']
            path=base+qid+'/'
            task=r['id']+'/'+qid
            outer=load(path+'outer-result')
            inner=load(path+'client/result')
            payload=load(path+'payload')
            req=load(path+'client/request')
            assert payload['stream'] is False and req==payload|plan['stream_cli_override']
            assert req==inputs.setdefault(qid,req) and req['messages'][-1]['content']==q['question']
            assert outer['task_id']==task and outer['state']=='child_exited' and outer['exit_code']==0
            assert outer['inner_result_identity']['sha256']==sha(record['attempt/'+path+'client/result.json'])
            assert inner['saved_body_sha256']==sha(record['attempt/'+path+'client/response.body'])
            assert inner['done'] and inner['status']=='completed_stop' and inner['http_status']==200 and not inner['error']
            if not i:
                usage=inner['usage']
                cache.append([usage['prompt_tokens'],usage['prompt_tokens_details']['cached_tokens'],usage['completion_tokens']])
            if grades[task]['quality_pass']:
                assert all(grades[task]['criteria'])
                group['passed'].append(qid)
            group['first'].append(inner['client_first_content_seconds'])
            group['elapsed'].append(inner['client_elapsed_seconds'])
            start,end=outer['submitted_offset_seconds'],outer['worker_started_offset_seconds']
            assert 0<=start<=end<=seconds and end-start==outer['queue_seconds']
            cuts.extend([(start,1),(end,-1)])
        t=area=waiting=0
        for x,delta in sorted(cuts):
            area+=waiting*(x-t)
            waiting+=delta
            t=x
        totals.append(area)
        assert waiting==0 and printed[1][len(rounds)].split()==[r['id'],*[str(round(v,3)) for v in [area,area/6,area/seconds]]]
        assert len(group['passed'])==r['effective_passes_final']
        rounds.append(group)
    assert cache==[[69,14,75],[69,68,98],[69,68,64],[69,68,57]]
    cases={}
    for j,group in enumerate([[v] for v in rounds]+[[rounds[0],rounds[3]],rounds[1:3]]):
        for metric,label in [('first','first_content'),('elapsed','inner_elapsed')]:
            stats=measure(group,metric)
            if j<4:
                saved=old['rounds'][j]['protocol_complete_'+label]
                for k in ['p50','p95']:assert isclose(stats[k],saved[k+'_seconds'],abs_tol=1e-13)
            cases[f'{j}-{metric}']=stats
    save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},pin=reader.PIN,archive=archive,extra=extra,sources=sources,
                   cases=cases,rounds=rounds,printed=printed,cache=cache,areas=totals,unreviewed_rate=first['effective_requests_per_second_final']))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
