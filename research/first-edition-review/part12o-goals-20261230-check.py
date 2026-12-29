"""Match 1215 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='04a294f1dac31a767d7ba689487da974b808f10c'
STEM='research/first-edition-review/part12o-goals-20261230'
TESTS=["tests/training-budget.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs","tests/resume-cursor.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('training-systems/'+path))==value for path,value in lab['sources'].items())
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    base='research/first-edition-review/part12-parallel-replay-20261230'
    row=base+'-72.json'
    assert lab['replay']==sha(files[row]) and lab['bundle']==sha(files['research/first-edition-review/part12_parallel.py'])
    replay=json.loads(files[row])
    assert replay['lab']==72 and replay['released'] and replay['driver']==sha(files[base+'.py'])
    for field in ('archive','pin','bundle'):assert lab[field]==replay[field]
    result=replay['result']
    report=json.loads(z.read('training-systems/labs/72-data-parallel-training/results/reference-linux-v1/run.json'))
    key=lambda x:sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
    assert replay['reference']==key(report)
    for field,digest in result.get('matched',{}).items():assert key(report[field])==digest
    second=base+'-73.json'
    other=json.loads(files[second])
    assert other['released'] and other['lab']==73 and other['driver']==replay['driver']
    assert lab['other']==sha(files[second]) and lab['sources']=={**replay['sources'],**other['sources']}
    assert other['reference']==key(json.loads(z.read('training-systems/labs/73-sharded-training-state/results/reference-v1/report.json')))
    assert other['result']['compared']==52 and result['compared']==432
    assert lab['boundary'][0]=='reference-v1 failed' and lab['boundary'][4]=='reference-linux-v1 complete'
    assert [int(r.split()[-1]) for r in lab['boundary'][1:4]+lab['boundary'][5:8]]==[2,0,0,2,2,2]
    assert lab['boundary'][8:]==['保存时的步号 3','0 [8, 8, 8]','1 [5, 5, 5]']
    saves=lab['checkpoints']
    assert saves['torch']=='2.8.0+cpu' and saves['loaded']==[[1,2],[2,4]]
    assert [errors for _,errors in saves['injected']]==[[],['update'],['save1'],['save2'],['update','save1']]
    for log,errors in saves['injected']:
        assert log.count('wait1')==1 and log.count('save2')==log.count('wait2')
    assert [[a[-1],b[-1]] for a,b in lab['scores']]==[[3,4],[2,3],[4,3],[3,2]]
    assert len(site['links'])==2 and len(site['states'])==100
    mib=2**20
    assert lab['table']==[[m*mib+64,q*mib,s,e] for m,q,s,e in [(26,0,12,12),(22,4,8,16),(15,6,10,20)]]
    def bytes_text(n):
        if n%mib>mib//2:return f'{n//mib+1} MiB − {mib-n%mib} B'
        return ' + '.join(f'{k} {u}' for k,u in zip(divmod(n,mib),['MiB','B']) if k)
    seen=set()
    for w,px,n,label,*data in site['states']:
        assert n==1215 and w in (320,1280) and px in (17,22)
        seen.add((w,px,label,data[0] if label=='resume' else None))
        if label=='exercise':assert data==[px==17]
        elif label=='resume':
            ix,out=data
            assert ix in range(4)
            for k,([ids,g,v,t],got) in enumerate(zip(lab['scores'][ix],out,strict=True)):
                a,b=ids
                assert got==[f'{a}、{b} 号',str([4,2,4,0][a//2]),f'{g:g}',f'{v:g}',
                             '已读完' if b==7 else f'{b+1} 号',t,k+3]
        else:
            i,j=map(int,label.split('-'))
            cap=[15*mib,15*mib+64,22*mib,24*mib,27*mib][i]
            limit=[11,15,18,20][j]
            unit='设备秒' if j else '秒'
            rows=[]
            fits=[]
            actual,=data
            for index,(mem,_,seconds,device) in enumerate(lab['table']):
                name='ABC'[index]
                spend=device if j else seconds
                diff=cap-mem
                yes=diff>=0 and spend<=limit
                if yes:fits.append((seconds,name))
                rows.append([diff,spend,yes])
                delta=('余 ' if diff>0 else '缺 ')+bytes_text(abs(diff)) if diff else '刚好放下'
                assert actual[index]==[f'{name} · {seconds} 秒结束','符合' if yes else '超出',delta,f'{spend} / {limit} {unit}']
            best=min(fits)[1] if fits else None
            assert lab['cases'][label]==[limit,rows,best]
            assert actual[3:]==['符合条件且最早结束的是 '+best if fits else '三种方案都超出预算',bytes_text(cap),f'{limit} {unit}']
    assert len(seen)==100 and len(lab['cases'])==20


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1215],TESTS,check)
