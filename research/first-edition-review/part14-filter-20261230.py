from importlib import import_module
from itertools import product
from math import comb
from pathlib import Path
from tempfile import TemporaryDirectory
from part11_proof import sha,read,digest
import sys,json

SELF=Path(__file__).resolve()
reader=import_module('part14-reader-replay-20261230')


def expected(n):
    # A strictly increasing retained subsequence is fixed by its set of values.
    good=sum(comb(n,k)*comb(4,k)*3**(n-k) for k in range(min(n,4)+1))
    return [7**n,7**n,6**n,good]


def sweep(functions):
    counts=[]
    first={}
    for size in range(9):
        passed=[0]*4
        for xs in product(range(-3,4),repeat=size):
            want=[v for v in xs if v in (0,1,2,3)]
            for i,fn in enumerate(functions):
                arg=list(xs)
                got=fn(arg)
                assert type(got) is list and got is not arg
                assert all(type(v) is int for v in got)
                assert tuple(arg)==xs and all(type(v) is int for v in arg)
                if got==want:passed[i]+=1
                elif fn.__name__ not in first:
                    first[fn.__name__]=dict(values=arg,expected=want,actual=got)
        print(size,passed,flush=True)
        assert expected(size)==passed
        counts.append(passed)
    return counts,first


def main():
    archive,files=reader.bundle()
    lab='labs/83-text-code-scoring/'
    source=files[lab+'scoring.py']
    task=json.loads(files[lab+'fixtures.json'])['code_task']
    assert task['contract']=='输入为长度0至8的list，元素为-3至3的int且不接受bool。返回新的list，逐项保留非负整数的原顺序和重复；不修改输入。'
    with TemporaryDirectory(prefix='filter-check-') as tmp:
        path=Path(tmp)/'scoring.py'
        path.write_bytes(source)
        sys.path.insert(0,tmp)
        import scoring
        assert Path(scoring.__file__)==path and digest(path)==sha(source)
        assert task['implementation_ids']==list(scoring.FUNCTIONS)==['comprehension','append_loop','positive_only_bug','sorted_unique_bug']
        invalid=[[True],[0]*9,[-4],[4],[0.0],(0,)]
        for values in invalid:
            try:scoring.check_integer_list(values)
            except ValueError:continue
            raise AssertionError(values)
        counts,first=sweep(tuple(scoring.FUNCTIONS.values()))
    assert not Path(tmp).exists()
    totals=list(map(sum,zip(*counts)))
    assert totals[0]==totals[1]==6725601
    result=dict(archive=archive,pin=reader.PIN,source=sha(source),driver=digest(SELF),released=True,
                ids=task['implementation_ids'],counts=counts,totals=totals,first=first,invalid=len(invalid))
    dst=SELF.with_suffix('.json')
    if dst.exists():assert read(dst)==result
    else:
        with dst.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write('\n')
    print(totals,first,'released')


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    main()
