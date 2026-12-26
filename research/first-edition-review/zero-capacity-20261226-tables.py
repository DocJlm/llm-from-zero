"""Recompute resident states for printed model sizes in ZeRO v3 Table 2. No GPU or model."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import pymupdf

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PAPER=ROOT/'.references/training-systems-sharding/zero-1910.02054v3.pdf'
CALCULATOR=ROOT/'docs/.vitepress/theme/utils/memory-estimate.mjs'
CASES=['limitBaseline','limitOptimizer','limitGradient','limitWeights','reportedBaseline','reportedOptimizer']


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def billion(s):
    assert s[-1] in 'BT'
    return Fraction(s[:-1])*(1 if s[-1]=='B' else 1000)


def printed():
    assert sha(PAPER)=='c531734c7d9ee647fda9b4f0e1a6abd6d58ad34e862bc945451b09032be3167e'
    with pymupdf.open(PAPER) as doc:
        page=doc[12]
        assert 'Max Theoretical Model Size' in page.get_text() and 'Measured Model Size' in page.get_text()
        lines=defaultdict(list)
        for x,y,_,_,value,*_ in page.get_text('words'):
            if 125<=y<180:
                lines[round(y)].append((x,value))
        assert len(lines)==5
        for i,line in enumerate(sorted(lines)):
            mp,gpus,*labels=[v for x,v in sorted(lines[line])]
            mp,gpus=int(mp),int(gpus)
            assert mp==2**i and gpus==64*mp and len(labels)==6
            yield mp,gpus,list(map(billion,labels))


def run():
    calls=[]
    expect=[]
    measures=defaultdict(list)
    for mp,gpus,labels in printed():
        dp=gpus//mp
        assert labels[0]>labels[-2] and labels[1]>labels[-1]
        for value,stage,case in zip(labels,[0,1,2,3,0,1],CASES,strict=True):
            # Assume uniform MP placement. DP only divides the states already sharded.
            local=value*10**9/mp
            weight=local*2/(dp if stage==3 else 1)
            grad=local*2/(dp if stage>=2 else 1)
            opt=local*12/(dp if stage else 1)
            raw=weight+grad+opt
            assert raw.denominator==1
            measures[case].append(int(raw))
            expect.append(int(raw))
            calls.append(dict(parametersB=float(value/mp),mode='full',weightBits=16,
                              gradientBits=16,ranks=dp,zeroStage=stage,deviceGB=32))
    command="""import {estimateMemory} from './docs/.vitepress/theme/utils/memory-estimate.mjs'
import {readFileSync} from 'node:fs'
const x=JSON.parse(readFileSync(0,'utf8'))
console.log(JSON.stringify(x.map(v=>estimateMemory(v).tensorBytes)))"""
    actual=json.loads(subprocess.check_output(['node','--input-type=module','-e',command],
                       input=json.dumps(calls).encode(),cwd=ROOT))
    assert actual==expect
    assert measures['limitBaseline']==[32000000000]*5
    assert measures['limitOptimizer']==[31825000000]*5
    assert measures['limitGradient']==[31950000000]*5
    assert measures['limitWeights']==[32000000000]*2+[31250000000]*3
    assert measures['reportedOptimizer']==[25962500000]+[26171875000]*4
    return dict(paper=sha(PAPER),page=13,program=sha(SELF),calculator=sha(CALCULATOR),
                grid=len(calls),order='MP 1, 2, 4, 8, 16 with DP 64',derivedBytes=measures,
                repeatedPaperTraining=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    data=run()
    output=SELF.with_suffix('.json')
    if output.exists():
        assert json.loads(output.read_bytes())==data
    else:
        output.write_bytes((json.dumps(data,indent=2,ensure_ascii=False)+'\n').encode())
    print(data['grid'],data['derivedBytes']['reportedOptimizer'])
