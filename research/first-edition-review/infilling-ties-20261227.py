"""Run Lab164 from the published-format archive and isolate a tie-breaking effect."""
from collections import Counter,defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
ZIP='docs/public/labs/stock-infilling/stock-infilling.zip'
EXPECTED={
    'docs/zh-cn/papers/fill-in-middle.md':'54afb5a3bde877b532f4013988bba3cae7b87e76856e5c60dd3ae27eac0fe8d2',
    'docs/zh-cn/labs/stock-infilling.md':'424347cbeb2b6249357db1a4e7e60bf16c75e14669ac26702348d706bbe6c3d8',
    ZIP:'71516b12a4190097a6af8995acb94c022fd95861f54ddaa22240bf6f3dd1a4d1'
}


def shipped(path):
    # The example in the online lesson can change after the audit.
    if path!=ZIP or not (ROOT/path).is_file():
        return subprocess.check_output(['git','--no-replace-objects','show',
             'f4f7095b4fc80b826b3b4385d6bd3db4b9257e96:'+path],cwd=ROOT)
    return (ROOT/path).read_bytes()


def replay():
    from io import BytesIO
    for path,expected in EXPECTED.items():
        assert sha256(shipped(path)).hexdigest()==expected
    with TemporaryDirectory() as temp:
        with ZipFile(BytesIO(shipped(ZIP))) as z:
            assert len(z.infolist())==12 and not z.testzip()
            z.extractall(temp)
        base=Path(temp)/'stock-infilling'
        def call(*args):
            return subprocess.check_output([sys.executable,'-B','-S','-X','utf8',*args],cwd=base)
        original=json.loads(call('verify.py','reference-run'))
        call('run.py','--out','my-run')
        new=json.loads(call('verify.py','my-run'))
        assert original==new and new['predictions']==1152 and new['exact_replay']
        for p in (base/'reference-run').iterdir():
            assert p.read_bytes()==(base/'my-run'/p.name).read_bytes()
        rows=[json.loads(s) for s in (base/'my-run/predictions.jsonl').read_bytes().splitlines()]
        split=json.loads((base/'my-run/split.json').read_bytes())
        record=json.loads((base/'my-run/manifest.json').read_bytes())
    assert not Path(temp).exists()
    return new,rows,split,record


def audit(rows,split):
    # Rebuild the table from the declared sequence layouts, independently of Counts.
    events={'入库':'+','退回仓库':'+','出库':'-','领走':'-'}
    def question(parent,event,mode):
        start=['def ','stock_',*str(parent).zfill(2),'(count):\n    return ','count',' ']
        tail=[' ',str(parent%9+1),'\n# ',event]
        given={'ar':start,'psm':['<pre>',*start,'<suf>',*tail,'<mid>'],
               'spm':['<pre>','<suf>',*tail,'<mid>',*start]}[mode]
        return ['<bos>',*given],[events[event],*(tail if mode=='ar' else []),'<end>']
    table=defaultdict(Counter)
    for rank,parent in enumerate(split['train']):
        for event in events:
            a,b=question(parent,event,('ar','psm','ar','spm')[rank%4])
            seq=a+b
            for i in range(1,len(seq)):
                for length in range(1+min(2,i)):
                    table[tuple(seq[i-length:i])][seq[i]]+=1
    assert table[()].total()==2784
    def inspect(given):
        return next(table[k] for k in (tuple(given[-2:]),tuple(given[-1:]),()) if k in table)
    def maximums(counts):
        return sorted(k for k,v in counts.items() if v==max(counts.values()))
    def proposal(given):
        span=[]
        for _ in range(4):
            token=maximums(inspect(given+span))[0]
            if token=='<end>':return span,True
            span.append(token)
        return span,False
    groups=defaultdict(Counter)
    accidents=[]
    for row in rows:
        if row['model']!='mixed':continue
        mode=row['format']
        group=groups[row['split']+'-'+mode]
        given,correct=question(row['parent'],row['event'],mode)
        best=maximums(inspect(given))
        assert row['first']==best[0] and row['target']==correct[0]
        group.update(n=1,tied=int(len(best)>1),first=int(row['first']==correct[0]),last=int(best[-1]==correct[0]))
        if mode=='ar':continue
        span,ended=proposal(given)
        assert (span,ended)==(row['span'],row['ended'])
        assert row['parses']
        if mode=='psm':
            assert span==[correct[0]] and ended and row['exact'] and row['behavior']
        else:
            assert not ended and span==['+',' ','3','\n# '] and not row['exact']
            passes=(correct[0]=='+' and row['parent']%9==2)
            assert row['behavior']==passes
            if passes:accidents.append([row['parent'],row['event']])
        group.update(stops=int(ended),passes=int(row['behavior']))
    assert len(groups)==6
    for split_name in ('dev','test'):
        for mode in ('ar','psm','spm'):
            item=groups[split_name+'-'+mode]
            assert item['n']==item['tied']==48
            assert (item['first'],item['last'])==((48,0) if mode=='psm' else (24,24))
    assert sorted(p for p,_ in accidents)==[38,38,65,65] and groups['test-spm']['passes']==0
    trace={}
    for mode in ('spm','psm'):
        given,_=question(62,'入库',mode)
        span,_=proposal(given)
        trace[mode]=[dict(context=(given+span[:i])[-2:],counts=dict(inspect(given+span[:i])))
                     for i in range(min(len(span)+1,4))]
    return dict(groups=groups,trace=trace,incidental=accidents)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    status,rows,split,saved=replay()
    result=dict(script=sha256(SELF.read_bytes()).hexdigest(),python=sys.version.split()[0],
                inputs=EXPECTED,report=status,archiveRun=saved,comparison=audit(rows,split))
    out=SELF.with_suffix('.json')
    if not out.exists():out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    assert json.loads(out.read_bytes())==result
    print(status,result['comparison']['trace'],result['comparison']['incidental'])
