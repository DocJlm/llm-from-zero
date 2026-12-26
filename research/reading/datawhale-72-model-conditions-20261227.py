"""Test only three reviewed pure functions from one hash-locked cell. No models or services."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
PATH = '02_PyTorch_Algorithms/72_Reserved_72.ipynb'
REPO = 'datawhalechina/llm-algo-leetcode'


def digest(b):
    return hashlib.sha256(b).hexdigest()


def run():
    src = (ROOT/'.references'/REPO/PATH).read_bytes()
    if digest(src) != '72a976c6d4949a82dbe361f2a41e845ae6f83f87e89d270b9e78ac5ecf3e61b0':
        raise ValueError('Unexpected source')
    cells = json.loads(src)['cells']
    code = ''.join(cells[9]['source'])
    if digest(code.encode()) != '417c893161fa76c9d6c414a143dadb9c1260e84f76cc3df5019f32081b2bcd21':
        raise ValueError('Unexpected cell')
    tree = ast.parse(code)
    names = ['build_deployment_case','compare_deployment_records','make_deployment_decision']
    assert all(isinstance(x, ast.FunctionDef) for x in tree.body)
    assert [x.name for x in tree.body] == names
    ns = {'__builtins__': dict(all=all, any=any, isinstance=isinstance, str=str, dict=dict,
                               tuple=tuple, sorted=sorted, len=len, list=list, sum=sum)}
    exec(compile(tree, '<fixed-cell-9>', 'exec'), ns)
    setup, compare, decide = [ns[n] for n in names]
    # These values are control inputs at decision thresholds, never a benchmark.
    def config(work):
        return setup('example', 'example', 'example', 'example', work)

    def probe(records):
        try:
            state = compare(records)
            choice = decide(state, 0.5, 100)
        except TypeError:
            return dict(error='TypeError')
        return dict(keysAgree=state['workload_consistent'], decision=choice['decision'],
                    kept=choice.get('accepted', []))

    def point(name, **extra):
        return dict(name=name, status='load_success', quality=0.5, ttft_ms=100, **extra)

    def key(v):
        return config(dict(length=v))['workload_key']

    a = point('example-A', workload_key=key(8))
    b = point('example-B', workload_key=key(16))
    no_key = [{k:v for k,v in row.items() if k!='workload_key'} for row in (a,b)]
    no_ttft = {k:v for k,v in a.items() if k!='ttft_ms'}
    samples = {
        'same': [a, point('example-B', workload_key=key(8))],
        'different': [a,b],
        'bothMissing': no_key,
        'oneMissing': [a,no_key[1]],
        'missingMeasurement': [no_ttft],
        'unsupportedOnly': [dict(name='example-A', status='unsupported', workload_key=key(8))],
        'unsupportedPeer': [a,dict(name='example-B', status='unsupported', workload_key=key(8))],
        'jsonRoundtrip': json.loads(json.dumps([a])),
        'listField': [point('example-A', workload_key=key([8,16]))],
        'empty': []
    }
    got = {k:probe(v) for k,v in samples.items()}
    assert got['same']==got['bothMissing']==dict(keysAgree=True,decision='accept',kept=['example-A','example-B'])
    assert got['different']==got['oneMissing']==dict(keysAgree=False,decision='reject',kept=[])
    assert got['missingMeasurement']['decision']=='tune'
    assert got['unsupportedOnly']==got['empty']==dict(keysAgree=True,decision='reject',kept=[])
    assert got['unsupportedPeer']==dict(keysAgree=True,decision='accept',kept=['example-A'])
    assert got['jsonRoundtrip']==got['listField']==dict(error='TypeError')
    assert config({})['status']=='invalid_config' and config({'length':-1})['status']=='ready'
    return dict(script=digest(HERE.read_bytes()), repository=REPO, path=PATH,
                sha256=digest(src), cell=9, cellSha256=digest(code.encode()),
                executed=names, syntheticConditions=True, deployments=0,
                emptyWorkload='invalid_config', negativeLength='ready', cases=got)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    obj = run()
    out = ROOT/'research/manifests'/(HERE.stem+'.json')
    if not out.exists():
        with out.open('x', encoding='utf8', newline='\n') as f:
            json.dump(obj,f,indent=2)
            f.write('\n')
    else:
        assert obj==json.loads(out.read_bytes())
    print(obj['cases'])
