"""Verify the shipped Lab65 run, train from scratch, resume step nine and verify again."""
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import sys
from part11_proof import HERE,PREFIX,digest,git,pack,read,run,sha

SELF=Path(__file__).resolve()
PIN='afa4543e20babab27a42f308202dd52602930ea7'
LAB='labs/65-small-reward-training/'
REF=LAB+'results/reference-v1/'
NEW=LAB+'results/my-run/'
REDACTED={REF+x for x in ('checks/final-report.json','checks/resume-invocation.json',
                          'checks/resume-process.json','resumed/execution-start.json')}


def key(data):
    return sha(json.dumps(data,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())


@contextmanager
def unpack():
    archive,raw=pack(PIN)
    with TemporaryDirectory(prefix='rl65-') as name,ZipFile(BytesIO(raw)) as z:
        top=Path(name).resolve()
        assert len(set(z.namelist()))==len(z.namelist())==167 and not z.testzip()
        sources={}
        changed=set()
        for item in z.infolist():
            k=item.filename.removeprefix(PREFIX)
            if item.is_dir() or not k.startswith((LAB,'research/reading/rl-training-course-','labs/28-transformer-block/decoder.py')):
                continue
            target=(top/k).resolve()
            assert item.filename==PREFIX+k and target.is_relative_to(top) and not target.exists()
            data=z.read(item)
            if data!=git(PIN,k):changed.add(k)
            sources[k]=sha(data)
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
        assert len(sources)==47 and changed==REDACTED
        yield top,archive,sources
    assert not top.exists()


def args(path):
    return [LAB+'check_saved.py','--run-dir',path+'main','--resume-dir',path+'resumed','--output',path+'checks']


def verify(top,path):
    result=json.loads(run(top,*args(path),'--verify-only'))
    assert result==dict(status='saved-identities-and-logical-states-verified',new_backward=0,new_rollout=0,new_test=0)
    return result


def compare(top):
    old,new=[read(top/k/'checks/final-report.json') for k in (REF,NEW)]
    same={}
    for part in ('main','resumed'):
        x,y=[read(top/k/part/'report.json') for k in (REF,NEW)]
        assert x.keys()==y.keys()
        fields=[k for k in x if k!='execution']
        same[part]={k:key(y[k]) for k in fields if x[k]==y[k]}
        assert set(same[part])==set(fields),set(fields)-set(same[part])
    for k in ('identity','verifier','test','total_counts'):
        assert old[k]==new[k]
    for k in ('rank','selected_outer','baseline_hash','selected_hash','heldout_not_yet_evaluated'):
        assert old['selection'][k]==new['selection'][k]
    assert new['selection']['heldout_not_yet_evaluated'] and new['selection']['selected_outer']==0
    assert len(new['checks'])==12 and all(r['passed'] for r in new['checks'])
    assert new['status']=='completed' and new['total_counts']['backward_completed']==129
    assert len(new['test'])==1
    runs=[k+'_execution' for k in ('main','resume','checker')]
    counts={k:new[k]['counts'] for k in runs}
    assert all(counts[k]==old[k]['counts'] for k in runs)
    return dict(environment=new['main_execution']['environment'],counts=counts,total=new['total_counts'],
                startedFrom='main/step-9.pt',matched=same,checks=[r['name'] for r in new['checks']],
                rank=new['selection']['rank'],test=key(new['test']),testCorrect=[new['test'][0][k]['C'] for k in ('equation','copy')])


def replay():
    assert sys.version_info[:2]==(3,12)
    with unpack() as (top,archive,sources):
        before=verify(top,REF)
        print('archive verified',flush=True)
        trained=json.loads(run(top,LAB+'train.py','--output',NEW+'main'))
        assert trained['status']=='training-complete-test-pending' and trained['counts']['backward_completed']==114
        print('90 SFT and 24 reward updates',flush=True)
        final=json.loads(run(top,*args(NEW)))
        assert final['checks']==12 and final['unique_test_models']==1
        print('15 restored reward updates and 1 model tested',flush=True)
        after=verify(top,NEW)
        receipt=compare(top)
        assert all(digest(top/k)==v for k,v in sources.items())
    return dict(pin=PIN,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),archive=archive,sources=sources,
                changed=sorted(REDACTED),before=before,after=after,**receipt,released=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    target=SELF.with_suffix('.json')
    if target.exists() and '--repeat' not in sys.argv:raise FileExistsError('Pass --repeat to run the experiment again')
    result=replay()
    if target.exists():assert read(target)==result
    else:
        with target.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print('released',result['environment'],result['total'])
