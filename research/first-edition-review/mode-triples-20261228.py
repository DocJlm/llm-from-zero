from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
from lab_archive_20261228 import PIN,source,extract,call,sha,save

SELF=Path(__file__).resolve()
import json
from collections import Counter

CASES={'146':'mode-boundaries','147':'state-budget'}


def rows(filename):
    return [json.loads(line) for line in filename.read_bytes().splitlines()]


LENGTHS="""import json
from codec import supervised
for line in open('my-data/train.jsonl',encoding='utf8'):
    item=json.loads(line)
    args=[item[k] for k in ['prompt','mode','answer','certificate']]
    if 'teacher_mode' in item:args.append(item['teacher_mode'])
    targets=supervised(*args)
    print(json.dumps([len(targets['x']),targets['targets'],targets['answer_targets']]))
"""


def inspect_data(work,many):
    sizes=[json.loads(x) for x in call(work,'-c',LENGTHS,stdlib=True).splitlines()]
    data=rows(work/'my-data/train.jsonl')
    assert len(data)==len(sizes)==(11520 if many else 7680)
    modes=['short','trace','auto'] if many else ['fast','trace']
    lengths={k:[] for k in modes}
    paired={}
    for item,observed in zip(data,sizes):
        n=lambda key:len(item[key].encode('utf8'))
        mode=item['mode']
        auto=mode=='auto'
        chosen=item['teacher_mode'] if auto else mode
        target=5+n('answer')+(n('certificate') if chosen=='trace' else 0)+int(auto)
        assert observed==[4-int(auto)+n('prompt')+target-1,target,n('answer')+2]
        lengths[mode].append(target)
        bag=paired.setdefault(item['id'],{})
        assert mode not in bag
        bag[mode]=(observed,chosen)
    assert len(paired)==3840
    assert all(set(bag)==set(modes) for bag in paired.values())
    choices=Counter()
    if many:
        for bag in paired.values():
            (n,a,r),choice=bag['auto']
            (k,b,s),_=bag[choice]
            choices[choice]+=1
            assert n==k and a==b+1 and r==s
    summary={k:dict(n=len(v),low=min(v),high=max(v),tokens=sum(v),above128=sum(x>128 for x in v)) for k,v in lengths.items()}
    return dict(forms=summary,tooLong256=sum(x[0]>256 for x in sizes),above128=sum(x[1]>128 for x in sizes),
                either=sum(x[0]>256 or x[1]>128 for x in sizes),teachers=dict(choices),
                firstPairs={k:list(v) for k,v in list(paired.items())[0][1].items()})


def exercise(work,key):
    many=key=='147'
    name=key+'-'+CASES[key]
    pack=extract(work,name,name+'/'+CASES[key]+'-v2.zip')
    runs=[]
    def cli(script,out,*args,std=False):
        print(key,out,flush=True)
        cmd=[script+'.py',*args,'--out',out]
        call(work,*cmd,stdlib=std,deadline=600)
        runs.append(dict(args=cmd,stdlib=std))
    data=['--data','my-data']
    cli('build-data','my-data',std=True)
    hashes={f.name:digest(f) for f in (work/'my-data').iterdir()}
    assert hashes=={f.name:digest(f) for f in (work/'data-v2').iterdir()}
    stats=inspect_data(work,many)
    print(key,stats,flush=True)
    for test in ('data','protocol','reference','scoring'):
        cli('check-'+test,'my-'+test+'-check',*(data if test in ('data','scoring') else []),std=not (many and test=='reference'))
    cli('estimate','my-estimate',std=True)
    cli('evaluate','my-frozen',*data,'--samples','generate-full-v2/samples.json',std=True)
    assert read(work/'my-frozen/results.json')==read(work/'score-v2/results.json')
    if many:
        cli('evaluate','my-split',*data,'--samples','generate-split-v2/samples.json',std=True)
        assert read(work/'my-split/results.json')==read(work/'score-split-v2/results.json')
    for test in (['state','model'] if many else ['model','routing','cache']):
        cli('check-'+test,'my-'+test+'-check',*(data if test=='model' else []))
    extra=['--batch-questions','2','--validation-questions','2'] if many else ['--batch','12','--validation-limit','12']
    train=[*data,'--updates','6','--validate-every','3',*extra]
    cli('train','my-full',*train)
    cli('train','my-paused',*train,'--stop-after','2')
    cli('train','my-resumed',*train,'--resume','my-paused/checkpoint.pt')
    logs=[(work/('my-'+stage)/'metrics.jsonl').read_bytes() for stage in ('full','paused','resumed')]
    steps=[[json.loads(row)['step'] for row in log.splitlines()] for log in logs]
    assert steps==[[1,2,3,4,5,6],[1,2],[3,4,5,6]] and logs[0]==logs[1]+logs[2]
    stats['trainingSteps']=steps
    settings=['--max-new','160'] if many else ['--max-new','12','--prefill','fast-empty']
    generate=[*data,'--checkpoint','my-full/checkpoint.pt','--limit','6',*settings]
    cli('generate','my-generated',*generate)
    cli('generate','my-gen-paused',*generate,'--stop-after','163' if many else '13')
    cli('generate','my-gen-resumed',*generate,'--resume','my-gen-paused/generation.pt')
    assert digest(work/'my-generated/samples.json')==digest(work/'my-gen-resumed/samples.json')
    cli('evaluate','my-score',*data,'--samples','my-generated/samples.json',std=True)
    cli('check-recovery','my-recovery-check',*data,'--train-full','my-full','--train-paused','my-paused','--train-resumed','my-resumed',
        '--gen-full','my-generated','--gen-paused','my-gen-paused','--gen-resumed','my-gen-resumed')
    recovery=read(work/'my-recovery-check/results.json')
    assert recovery['passed']
    score=read(work/'my-score/results.json')
    sam=read(work/'my-generated/samples.json')
    orig=read(work/'generate-full-v2/samples.json')
    assert sam['complete'] and len(sam['rows'])==score['total_requests']==(18 if many else 12)
    assert score['parseable']==score['correct']==0
    assert len({x['world_id'] for x in sam['rows']})==1
    used=Counter()
    for x in sam['rows']:
        assert len(x['tokens'])==x['output_tokens']
        used[x['mode']]+=len(x['tokens'])
    print('tokens',key,used,'same rows',sam['rows']==orig['rows'],flush=True)
    assert used==({'short':638,'trace':637,'auto':543} if many else {'fast':71,'trace':72})
    files={p.relative_to(work).as_posix():digest(p) for d in work.glob('my-*') for p in d.iterdir()
           if p.name in ('results.json','samples.json','metrics.jsonl','estimates.json','training-audit.json','generation-audit.json')}
    return dict(pack=pack,runs=runs,data=hashes,stats=stats,files=files,tokenCounts=dict(used),
                frozenEqual=read(work/'my-frozen/results.json')==read(work/'score-v2/results.json'),
                originalRowsMatch=sam['rows']==orig['rows'],originalTokensMatch=[r['tokens'] for r in sam['rows']]==[r['tokens'] for r in orig['rows']],
                correct=score['correct'],parseable=score['parseable'],requests=score['total_requests'],
                trainRejected=len(recovery['training_rejections']),generateRejected=len(recovery['generation_rejections']))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    key=sys.argv[1]
    assert key in CASES
    with TemporaryDirectory(prefix='mode-'+key+'-') as d:
        report=exercise(Path(d).resolve(),key)
    assert not Path(d).exists()
    name='docs/zh-cn/labs/'+CASES[key]+'.md'
    result=dict(program=digest(SELF),author=PIN,helper=digest(HERE/'lab_archive_20261228.py'),
                pages={name:sha(source(name))},results=report,released=True)
    out=HERE/('mode-'+key+'-20261228.json')
    if out.exists():assert read(out)==result
    else:write(out,result)
