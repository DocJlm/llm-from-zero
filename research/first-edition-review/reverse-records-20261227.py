"""Run the two textbook examples and keep a separate record of intentional changes."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import re
import sys
import torch

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
DOC=ROOT/'docs/zh-cn/course'
BASIC=DOC/'02-computer-python/variables-branches-loops.md'
ADV=DOC/'11-reinforcement/baselines-values-advantages.md'
SITE=ROOT/'docs/.vitepress/theme'
OUT=SELF.with_suffix('.json')


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def source(page,key):
    blocks=re.findall(r'^\x60\x60\x60python\n(.*?)^\x60\x60\x60',page.read_text('utf8'),re.M|re.S)
    block,=[s for s in blocks if key in s]
    return block


def basic():
    code=source(BASIC,'range(len(records) - 1, -1, -1)')
    expression='len(records) - 1, -1, -1'
    rows=[]
    for sample in [[8,10,6,0],[0,10,6,8],[8],[]]:
        for loop in [expression,'len(records) - 1, 0, -1','len(records), 0, -1']:
            text=code.replace('[8, 10, 6, 0]',repr(sample)).replace(expression,loop)
            stream=StringIO()
            namespace={}
            try:
                with redirect_stdout(stream):exec(compile(text,'practice_record.py','exec'),namespace)
            except IndexError:
                assert loop=='len(records), 0, -1' and sample
                error=namespace['index']
                assert error==len(sample)
            else:error=None
            values=[list(map(int,line.split())) for line in stream.getvalue().splitlines()]
            rows.append(dict(input=sample,arguments=loop,printed=values,indexError=error))
    assert rows[0]['printed']==[[3,0,0],[2,6,6],[1,10,16],[0,8,24]]
    assert rows[1]['printed']==rows[0]['printed'][:-1]
    assert rows[3]['printed'][-1][-1]==rows[4]['printed'][-1][-1]==24
    assert len(rows[3]['printed'])==4 and len(rows[4]['printed'])==3
    assert [i for i,r in enumerate(rows) if r['indexError'] is not None]==[2,5,8]
    assert [i for i,r in enumerate(rows) if r['indexError'] is None and not r['printed']]==[7,9,10,11]
    return rows


def advanced():
    code=source(ADV,'range(reward.shape[1] - 1, -1, -1)')
    key='range(reward.shape[1] - 1, -1, -1)'
    assert code.count(key)==1 and code.count('torch.testing.assert_close')==1
    rows=[]
    for loop,order,want in [
        (key,[1,0],[[1.03,1.5],[3.622,5.1]]),
        ('range(1, 0, -1)',[1],[[0.,1.5],[0.,5.1]]),
        ('range(2)',[0,1],[[-.05,1.5],[-.05,5.1]])]:
        body=code.replace(key,loop)
        seen=[]
        # Record actual visits to the assignment line without rewriting the examples.
        def trace(frame,event,arg):
            if frame.f_code.co_filename!='advantage.py':return None
            if event=='line' and frame.f_lineno==line:
                seen.append(frame.f_locals['t'])
            return trace
        line,=[i for i,text in enumerate(body.splitlines(),1) if 'advantage[:, t] =' in text]
        namespace={}
        stream=StringIO()
        old=sys.gettrace()
        sys.settrace(trace)
        try:
            with redirect_stdout(stream):exec(compile(body,'advantage.py','exec'),namespace)
        except AssertionError:
            assert loop!=key
            passed=False
        else:passed=True
        finally:sys.settrace(old)
        result=namespace['advantage']
        assert result.device.type=='cpu' and result.dtype==torch.float64
        assert seen==order and passed==(loop==key) and bool(stream.getvalue())==passed
        torch.testing.assert_close(result,torch.tensor(want,dtype=result.dtype),rtol=0,atol=1e-12)
        rows.append(dict(expression=loop,order=seen,advantage=result.tolist(),originalAssertionPassed=passed))
    return rows


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    paths=[BASIC,ADV,SITE/'utils/reverse-records.mjs',SITE/'components/ReverseRecords.vue']
    result=dict(program=digest(SELF),inputs={p.relative_to(ROOT).as_posix():digest(p) for p in paths},
                python=sys.version.split()[0],torch=str(torch.__version__),device='cpu',
                basic=basic(),advanced=advanced(),training=False)
    data=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    if OUT.exists():assert OUT.read_bytes()==data
    else:OUT.write_bytes(data)
    print('tested',len(result['basic']),len(result['advanced']),digest(OUT))
