"""Measure effective CLI values and the examples actually consumed. All fixtures stay local."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import ast
import json
import subprocess
import sys

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
BOOK=ROOT/'docs/zh-cn'
LAB='labs/04-practice-audit/'
ARCHIVE=ROOT/'docs/public/labs/first-four-labs/first-four-labs.zip'
FILES=['audit.py','practice_tools.py','practice_io.py','data/practice.jsonl','configs/default.json']
DEMO=BOOK/'course/02-computer-python/command-line-and-config.md'
PAGE=BOOK/'course/04-neural-networks/data-and-batches.md'
TASKS=BOOK/'labs/practice-audit.md'


def sha(data):
    return sha256(data).hexdigest()


def run(folder,script,*args):
    output=subprocess.run([sys.executable,'-B','-X','utf8',script,*args],cwd=folder,
                          capture_output=True,timeout=70)
    return output.returncode,output.stdout.decode('utf8').splitlines(),output.stderr.decode('utf8').splitlines()


def cli():
    example=DEMO.read_text('utf8').split('```python\n',1)[1].split('\n```',1)[0]
    assert 'allow_abbrev' not in example and 'action="store_true"' in example
    exercise=TASKS.read_text('utf8').split('{#two-thresholds}')[1].split('```shell\n',1)[1].split('\n```')[0]
    demo=DEMO.read_text('utf8').split('{#twice-rate}')[1].split('## 一组')[0]
    manifest=ARCHIVE.parents[1]/'archive-checksums.txt'
    key=ARCHIVE.relative_to(ROOT/'docs/public').as_posix()
    digest=sha(ARCHIVE.read_bytes())
    assert digest+'  '+key in manifest.read_text('utf-8-sig').splitlines()
    cases=[]
    with TemporaryDirectory(prefix='cli-lab-') as tmp:
        folder=Path(tmp)
        with ZipFile(ARCHIVE) as src:
            for file in FILES:
                member,=[n for n in src.namelist() if n.endswith(LAB+file)]
                data=src.read(member)
                assert data==(ROOT/(LAB+file)).read_bytes()
                dst=folder/(LAB+file)
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_bytes(data)
        (folder/'options_demo.py').write_text(example,encoding='utf8')
        for raw,code,value,count in [
            ('',0,0.8,2),('--target 0.5',2,None,None),
            ('--target-rate 0.9 --target-rate 0.5',0,0.5,3),
            ('--target-rate 0.5 --target-rate 0.9',0,0.9,1),
            ('--target-rate 1.2 --target-rate 0.5',0,0.5,3),
            ('--target-rate 0.5 --target-rate 1.2',1,None,None),
            ('--target-rate xyz --target-rate 0.5',2,None,None),
            ('--target-rate 0.9 --target-rate 0',0,0.0,4)]:
            rc,out,err=run(folder,LAB+'audit.py',*raw.split())
            assert rc==code,(raw,rc,err)
            if rc==0:
                report=json.loads('\n'.join(out))
                stats=report['summary']
                assert report['target_rate']==value and stats['met_count']==count
                assert (stats['total_correct'],stats['total_questions'],stats['accuracy'])==(28,40,0.7)
                assert not err
            else:
                assert err and not out
                if rc==1:
                    assert 'target_rate' in err[-1]
            cases.append(dict(arguments=raw,exit=rc,rate=value,met=count))
        demos=[]
        for raw,code,rate,extra in [
            ('',0,'0.8',False),('--target 0.5',0,'0.5',False),
            ('--target-rate 0.9 --target-rate 0.5',0,'0.5',False),
            ('--show-config',0,'0.8',True),('--show-config true',2,None,False)]:
            rc,out,err=run(folder,'options_demo.py',*raw.split())
            assert rc==code
            if not rc:
                assert out[1].endswith(rate) and len(out)==2+int(extra) and not err
            else:
                assert err and not out
            demos.append(dict(arguments=raw,exit=rc,rate=rate,extra=extra))
        assert exercise.splitlines()==['python -X utf8 '+LAB+'audit.py '+x['arguments'] for x in cases[2:4]]
        for x in demos[1:3]:
            assert 'python -X utf8 options_demo.py '+x['arguments'] in demo
    assert not folder.exists()
    return dict(archive=digest,example=sha(example.encode()),audit=cases,demo=demos)


def loaders():
    import torch
    from torch.utils.data import DataLoader,TensorDataset,DistributedSampler
    torch.set_num_threads(1)
    module=ROOT/'labs/15-batches-loss-optimization/batches_loss_optimization.py'
    tree=ast.parse(module.read_bytes())
    source,=[n for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='ROWS']
    data=ast.literal_eval(source.value)
    assert [(str(n),x,y) for n,x,y in data]==[('t1',1,3),('t2',2,5),('t3',4,8),('t4',5,11)]
    ds=TensorDataset(torch.arange(len(data)),torch.tensor([int(x) for _,x,_ in data]),
                     torch.tensor([int(y) for _,_,y in data]))
    events=[]
    for order in permutations(range(4)):
        for drop in [False,True]:
            loader=DataLoader(ds,batch_size=3,sampler=order,drop_last=drop,num_workers=0)
            seen=[]
            total=0
            for ids,x,y in loader:
                seen+=ids.tolist()
                total+=(2*x-y).square().sum().item()
            assert seen==list(order[:3] if drop else order)
            assert total==(3 if not drop or order[-1]==2 else 2)
            events.append(dict(drop=drop,seen=seen,error=total,used=str(Fraction(total,len(seen))),
                               nominal=str(Fraction(total,len(ds)))))
    subset=[v for v in events if v['drop']]
    assert Counter(v['used'] for v in subset)=={'2/3':18,'1':6}
    def mean(key):
        return sum(Fraction(v[key]) for v in subset)/len(subset)
    assert mean('used')==Fraction(3,4) and mean('nominal')==Fraction(9,16)
    sizes=[]
    for n in [60000,10000]:
        for drop in (False,True):
            parts=list(DataLoader(torch.arange(n),batch_size=256,num_workers=0,drop_last=drop))
            ids=torch.cat(parts)
            assert torch.equal(ids,torch.arange(len(ids)))
            assert len(ids)==(n//256*256 if drop else n)
            sizes.append(dict(items=n,drop=drop,batches=len(parts),seen=len(ids),last=len(parts[-1])))
    split=[]
    errors=[1,1,0,1,4]
    for crop in (False,True):
        for tail in (False,True):
            local=[]
            for rank in range(2):
                sampler=DistributedSampler(range(5),num_replicas=2,rank=rank,shuffle=False,drop_last=crop)
                loader=DataLoader(range(5),batch_size=2,sampler=sampler,drop_last=tail,num_workers=0)
                local.append([int(j) for batch in loader for j in batch])
            ids=local[0]+local[1]
            assert local==([[0,2],[1,3]] if crop or tail else [[0,2,4],[1,3,0]])
            s=sum(errors[i] for i in ids)
            assert (s,len(ids))==((3,4) if crop or tail else (8,6))
            split.append(dict(samplerDrop=crop,loaderDrop=tail,consumed=local,total=s,count=len(ids)))
    assert sum(errors)==7
    return dict(torch=torch.__version__,rows=data,events=events,retainedMean=str(mean('used')),
                dividedByFour=str(mean('nominal')),counts=sizes,distributedSampler=split,
                processes=1,updates=0,modelDownloads=0)


def snippet():
    program=PAGE.read_text('utf8').split('{#which-three}',1)[1].split('```python\n',1)[1].split('\n```',1)[0]
    with TemporaryDirectory(prefix='loader-') as tmp:
        folder=Path(tmp)
        (folder/'which_three.py').write_text(program,encoding='utf8')
        rc,out,err=run(folder,'which_three.py')
        assert rc==0 and not err,err
        assert out==['3 3 2 0.6666666666666666 0.5','2 3 3 1.0 0.75'],out
        (folder/'which_three.py').write_text(program.replace('drop_last=True','drop_last=False'),encoding='utf8')
        rc,full,err=run(folder,'which_three.py')
        assert rc==0 and not err and full==['3 4 3 0.75 0.75','2 4 3 0.75 0.75']
    assert not folder.exists()
    return dict(program=sha(program.encode()),lines=out,retained=full)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    result=json.loads(json.dumps(dict(python=sys.version.split()[0],program=sha(SELF.read_bytes()),
                            cli=cli(),loaders=loaders(),snippet=snippet(),temporaryRemoved=True)))
    out=SELF.with_suffix('.json')
    if out.exists():
        assert json.loads(out.read_bytes())==result
    else:
        with out.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,ensure_ascii=False)
            f.write('\n')
    print(result['loaders']['counts'],result['snippet']['lines'])
