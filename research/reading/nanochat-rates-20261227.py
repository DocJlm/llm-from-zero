"""Replay only arithmetic statements from two fixed nanochat versions. No trainers are imported."""
import ast
from decimal import Decimal
from fractions import Fraction
from hashlib import sha1, sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
REF = ROOT/'.references'
MAN = ROOT/'research/manifests'
LEDGER = HERE.with_name('code-your-own-llm-tiers-20261227.jsonl')
PINS = {
    'old': 'eb11bb0e2e3538d373ef92e43706c244a063bd66',
    'merge': 'dfc88334b61a3acaf3ec3e61d415d160214f07e9',
}
FILES = [
    ('oldbase22', 'old', 'scripts/base_train.py', '2570a727c5e75a8c3e022b4ac1239147696ffc9e'),
    ('oldmid22', 'old', 'scripts/mid_train.py', 'eedb2620244905a3c87a2e6b039703bd863ed6d0'),
    ('mergebase22', 'merge', 'scripts/base_train.py', 'ddd2c987195017431cf8b124e0dcbec8c5c8c689'),
    ('mergemid22', 'merge', 'scripts/mid_train.py', '6c2b82f685bbc88ca540622350241d71876afa92'),
    ('run100022', 'merge', 'run1000.sh', '6f454e0a8393fdee500cf237dcef0651894faaf3'),
    ('lic22', 'merge', 'LICENSE', '72d95c190c0d14341d5b0720e28c88fb58690821'),
]


def blob(data):
    return sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()


def identity(data):
    return dict(bytes=len(data), sha256=sha256(data).hexdigest(), blob_sha=blob(data))


def scripts():
    m = json.loads((MAN/'datawhalechina--code-your-own-llm.json').read_bytes())
    lessons = {x['path']:x for x in [json.loads(s) for s in LEDGER.read_text('utf8').splitlines()]}
    results = {}
    sub = [f for f in m['files'] if f['path'].endswith('.sh')]
    assert {f['path'] for f in sub} == set(lessons) and len(sub) == 6
    prefix = REF/m['repository']
    for row in sub:
        k = row['path']
        old = lessons[k]
        data = (prefix/k).read_bytes()
        assert identity(data) == {key:old[key] for key in ('bytes','sha256','blob_sha')}
        assert row['blob_sha'] == blob(data) and row['bytes'] == len(data)
        assert old['commit'] == m['commit'] and old['status'] == 'full_text_read'
        lines = data.decode().splitlines()
        assert len(lines) == old['lines']
        program = '\n'.join(s for s in lines if not s.lstrip().startswith('#')).replace('\\\n', ' ')
        shards = [int(v) for v in re.findall(r'nanochat\.dataset -n (\d+)', program)]
        main, = [s for s in program.splitlines() if 'scripts.base_train' in s]
        depth, = re.findall(r'--depth=(\d+)', main)
        launch = re.findall(r'--nproc_per_node=(\d+)', main)
        results[Path(k).stem] = dict(depth=int(depth), processes=int(launch[0]) if launch else 1,
            datasetArguments=shards, waitForDownload='wait $DATASET_DOWNLOAD_PID' in program,
            chatRL='scripts.chat_rl' in program, web='scripts.chat_web' in program,
            evalURL='EVAL_BUNDLE_URL=' in program)
    order = sorted(results)
    assert [results[k]['depth'] for k in order] == [10,16,20,32,4,4]
    assert [results[k]['processes'] for k in order] == [1,8,8,8,1,1]
    assert [results[k]['datasetArguments'] for k in order] == [[4,40],[8,240],[8,240],[16,800],[4],[4]]
    assert {k for k in results if results[k]['chatRL']} == set(order[:3])
    assert {k for k in results if results[k]['web']} == {order[0],order[3]}
    assert {k for k in results if results[k]['waitForDownload']} == set(order[:3])
    assert {k for k in results if not results[k]['evalURL']} == {order[-1]}
    license_text = (prefix/'LICENSE').read_bytes()
    assert blob(license_text) == next(f['blob_sha'] for f in m['files'] if f['path']=='LICENSE')
    return dict(inputs=identity(LEDGER.read_bytes()), commit=m['commit'], repository=m['repository'],
                license=identity(license_text), commands=results), (prefix/'docs/Chapter02/scripts/Linux-Tier-4.sh').read_text('utf8')


def project():
    notes, code = {}, {}
    for key, v, file, expected in FILES:
        data = (REF/'nanochat-throughput-20261227'/(key+'.source')).read_bytes()
        if blob(data) != expected:
            raise ValueError(file)
        notes[key] = dict(url='https://github.com/karpathy/nanochat/blob/'+PINS[v]+'/'+file,
                          **identity(data))
        code[key] = data.decode().splitlines()
    return notes, code


def expression(line, version):
    src = ast.parse(line.strip())
    numerator = 'world_tokens_per_fwdbwd' if version=='old' else 'total_batch_size'
    expected = ast.parse('tok_per_sec = int('+numerator+' / dt)')
    if ast.dump(src) != ast.dump(expected):
        raise ValueError('Unreviewed operation')
    return compile(src, '<token rate>', 'exec')


def rate(program, micro, whole, seconds):
    ns = dict(world_tokens_per_fwdbwd=micro, total_batch_size=whole, dt=seconds, __builtins__={'int':int})
    exec(program,ns)
    return ns['tok_per_sec']


def replay(source):
    meta, code = project()
    run = code['run100022']
    counterpart = source.splitlines()
    assert run[:3]==counterpart[:3] and run[5:]==counterpart[4:]
    assert run[51:62]==counterpart[50:61]
    assert '8 x 2048 = 16,384' in run[51] and '131,072' in run[52]
    assert '524,288' in run[53] and 'steps: 4' in run[53]
    assert '37,580,963,840' in run[57] and 71680*524288 == 37580963840
    variants, changes = {}, {}
    for model, line, start, end in [('base',297,265,290), ('mid',271,238,261)]:
        a, b = [code[v+model+'22'] for v in PINS]
        assert [i for i,(x,y) in enumerate(zip(a,b,strict=True),1) if x!=y]==[line]
        boundaries = '\n'.join(b[start-1:end])
        markers = ('t0 = time.time()', 'for micro_step in range(grad_accum_steps)',
                   'loss.backward()', 'next(train_loader)', 'opt.step()', 'model.zero_grad(',
                   't1 = time.time()', 'dt = t1 - t0')
        order = [boundaries.index(s) for s in markers]
        assert order == sorted(order)
        assert 'num_flops_per_token * total_batch_size / dt' in b[line]
        changes[model] = dict(timed=[start,end], changedLine=line)
        variants[model] = [expression(lines[line-1], v) for v,lines in zip(PINS,[a,b])]
    tests = []
    for scope, p, size, length, accum, seconds in [
            ('noAccum',2,4,8,1,0.25), ('four',2,4,8,4,0.25), ('round',1,1,5,3,0.75)]:
        micro = p*size*length
        total = micro*accum
        answer = [int(Fraction(q)/Fraction(seconds)) for q in [micro,total]]
        for pair in variants.values():
            assert [rate(fn,micro,total,seconds) for fn in pair]==answer
        tests.append(dict(case=scope, count=micro, accumulation=accum, seconds=seconds,
                          old=answer[0], corrected=answer[1]))
    assert [(v['old'],v['corrected']) for v in tests]==[(256,256),(256,1024),(6,20)]
    historical = []
    for n in (61,62):
        time_ms, speed = re.search(r'dt: ([.\d]+)ms \| tok/sec: ([\d,]+)',run[n-1]).groups()
        speed = int(speed.replace(',',''))
        dt = Decimal(time_ms)/1000
        exact = [int(Fraction(v)/Fraction(dt)) for v in (131072,524288)]
        assert exact[0] == speed
        for pair in variants.values():
            assert [rate(fn,131072,524288,float(dt)) for fn in pair]==exact
        # Conservative inclusive bounds using the displayed millisecond precision.
        delta = Decimal('0.000005')
        bounds = [[int(Decimal(q)/(dt+delta)), int(Decimal(q)/(dt-delta))]
                  for q in (131072,524288)]
        historical.append(dict(line=n, printedMs=time_ms, printedRate=speed,
                               positionsFromDisplay=str(dt*speed), fromDisplay=exact, bounds=bounds))
    return dict(repository='karpathy/nanochat', versions=PINS, inputs=meta, timing=changes,
                examples=tests, displayedRows=historical, trained=False, measuredHere=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable checks')
    info, tier = scripts()
    result = dict(script=identity(HERE.read_bytes()), lessons=info, comparison=replay(tier))
    out = MAN/(HERE.stem+'.json')
    if not out.exists():
        with out.open('x',encoding='utf8',newline='\n') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
    else:
        assert result == json.loads(out.read_bytes())
    print(result['comparison']['displayedRows'])
