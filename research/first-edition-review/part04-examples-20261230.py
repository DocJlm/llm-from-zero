"""Compare all Part IV listings by content with the last complete pass; rerun on CPU on request."""
from hashlib import sha256
from importlib import import_module
import json
import math
from pathlib import Path
import sys

previous = import_module('part04-listings-20261229')
HERE, ROOT = previous.HERE, previous.ROOT
SELF = Path(__file__).resolve()
BASE = '1447815236f0db44eceb2846d93541b439099fbe'
PIN = '9c3aab35a7a241347169d92c0e1cf0f0788f7a2b'
DATA = HERE/'part04-goals-20261229-examples.json'
CPU = HERE/'part04-cpu.py'
ARTICLE = ROOT/'docs/zh-cn/course/04-neural-networks/optimizers-and-learning-rate.md'


def sha(data):
    return sha256(data).hexdigest()


def frozen():
    original = previous.read(BASE, DATA)
    prior = json.loads(original)
    assert previous.read(PIN, DATA)==original
    assert len(prior['rows'])==61
    old = {(n,j):(label,val) for n,j,label,val in prior['rows']}
    assert len(old)==61
    for name,expected in prior['inputs'].items():
        if name.endswith('.md'):continue
        assert sha(previous.read(PIN,ROOT/name))==expected
    pages = sorted(p for p in prior['inputs'] if p.endswith('.md'))
    assert len(pages)==13
    labels = {p['chapter']:p['number'] for p in json.loads(previous.read(BASE,HERE/'part04-cpu.json'))['pages']}
    matches = {}
    files = {}
    for name in pages:
        path = ROOT/name
        n = labels[path.stem]
        before,now = previous.read(BASE,path),previous.read(PIN,path)
        assert sha(before)==prior['inputs'][name] and (before!=now)==(path==ARTICLE)
        files[name]=sha(now)
        old_code,code = previous.blocks(before),previous.blocks(now)
        assert len(set(old_code.values()))==len(old_code)
        mapped = {body:j for j,body in old_code.items()}
        for j, body in code.items():
            k = mapped.get(body)
            matches[n,j] = [k, sha(body.encode())]
    assert sorted((n,k) for (n,j),(k,_) in matches.items() if k is not None)==sorted(old)
    assert [key for key,(k,_) in matches.items() if k is None]==[(409,3)]
    return files, matches, old, sha(original)


def epsilon(text):
    lines = [list(map(float,line.split())) for line in text.splitlines()]
    assert len(lines)==2
    for (n,a,b,c),t in zip(lines,[1,10],strict=True):
        assert n==t
        assert abs(a-.05)<1e-14 and abs(c-.05)<1e-14
        assert abs(b-.1/(1+1/math.sqrt(1-.99**t)))<1e-14


def check(saved):
    files,matches,old,initial = frozen()
    assert saved['author']==PIN and saved['reference']==BASE and saved['baseReport']==initial
    assert saved['program']==sha(SELF.read_bytes()) and saved['files']==files
    assert saved['torch']=='2.8.0+cpu' and saved['numpy']=='2.5.3' and saved['device']=='cpu'
    assert saved['python'].startswith('3.12.')
    assert len(saved['runs'])==len(matches)==62
    seen=set()
    for n,j,k,codehash,value in saved['runs']:
        assert (n,j) not in seen and matches[n,j]==[k,codehash]
        seen.add((n,j))
        if k is None:
            epsilon(value)
        elif old[n,k][0]=='timing':
            assert (n,k)==(413,7)
            assert previous.check_result(n,k,value,{k:{'fence':6}})=='timing'
        else:
            label,expected=old[n,k]
            assert value==(expected if label=='sameOutput' else sha(expected.encode())), (n,j)
    assert seen==matches.keys()


def run():
    runner=import_module('part04-cpu')
    files,matches,old,prior=frozen()
    assert runner.torch.__version__=='2.8.0+cpu' and runner.numpy.__version__=='2.5.3'
    def verify_inputs():
        assert sha(CPU.read_bytes())==sha(previous.read(PIN,CPU))
        assert all(sha((ROOT/k).read_bytes())==h for k,h in files.items())
        helper=ROOT/'labs/16-validation-checkpoints/validation_checkpoints.py'
        assert helper.read_bytes()==previous.read(PIN,helper)
    verify_inputs()
    rows=[]
    for page in runner.check_pages():
        n=page['number']
        name=(previous.PAGES/(page['chapter']+'.md')).relative_to(ROOT).as_posix()
        assert page['sha256']==files[name]
        for result in page['runs']:
            j=result['fence']
            assert not result['stderr'],(n,j,result['stderr'][:120])
            k,h=matches[n,j]
            text=result['stdout']
            value=text if k is None or old[n,k][0]=='timing' else sha(text.encode())
            rows.append([n,j,k,h,value])
        print('executed',n,len(page['runs']),flush=True)
    verify_inputs()
    return dict(author=PIN,reference=BASE,baseReport=prior,program=sha(SELF.read_bytes()),files=files,
                python=sys.version.split()[0],torch=runner.torch.__version__,numpy=runner.numpy.__version__,
                device=runner.torch.zeros(1).device.type,runs=rows)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    output=SELF.with_suffix('.json')
    if sys.argv[1:] in (['--record'],['--run']):
        data=run()
        check(data)
        if sys.argv[1]=='--record':
            with output.open('x',encoding='utf8',newline='\n') as f:
                json.dump(data,f,indent=2,ensure_ascii=False)
                f.write('\n')
    elif len(sys.argv)==1:
        check(json.loads(output.read_bytes()))
    else:
        raise ValueError('Optional flags are --run or --record')
    print('verified 62 listings including 60 unchanged outputs, timing and epsilon')
