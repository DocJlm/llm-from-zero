"""Re-run the lesson snippets with the actual Lab154 modules from the reader ZIP."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import re
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,digest

SELF=Path(__file__).resolve()
PAGES=["docs/zh-cn/models/mimo-7b.md","docs/zh-cn/papers/hunyuan3d21.md","docs/zh-cn/models/minimax-h3.md","docs/zh-cn/models/minimax-music3.md"]
LAB='154-star-surface'
ARCHIVE='docs/public/labs/'+LAB+'/star-surface-workflow-v1.zip'
BASE='a68f74beb68a1fb5ddb4422821dcc08e5e8b9118'


def extract(slug,body):
    assert body.count('{#'+slug+'}')==1
    return body.split('{#'+slug+'}',1)[1].split('```python\n',1)[1].split('```',1)[0]


def example(folder,code):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    env.pop('PYTHONPATH',None)
    p=subprocess.run([sys.executable,'-B','-X','utf8','-'],cwd=folder,env=env,input=code.encode(),
                     capture_output=True,timeout=60)
    assert not p.returncode and not p.stderr,p.stderr.decode('utf8','replace')[-500:]
    return p.stdout.decode('utf8').splitlines()


def replay(bundle):
    docs=[(ROOT/f).read_text('utf8') for f in PAGES]
    inline=lambda body:set(re.findall(r'\]\((https://[^ )\n]+)\)',body))
    refs={}
    for name,now in zip(PAGES,docs,strict=True):
        prior=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT).decode()
        divider='\r\n---\r\n' if prior.startswith('---\r\n') else '\n---\n'
        raw=(ROOT/name).read_bytes().decode('utf8')
        assert divider in raw and divider in prior
        assert raw.split(divider,1)[0]==prior.split(divider,1)[0]
        assert inline(now)>=inline(prior)
        refs[name]=sorted(inline(now)-inline(prior))
    assert digest(bundle) in (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8')
    records=read(HERE/'mimo-headers-20261227.json')
    assert records['script']==digest(HERE/'mimo-headers-20261227.py')
    stock=read(HERE/'mimo-distribution-20261227.json')
    assert records['prior']==digest(HERE/'mimo-distribution-20261227.json')
    assert stock['script']==digest(HERE/'mimo-distribution-20261227.py')
    models=list(records['models'].values())
    assert len(models)==len({r['shardList'] for r in stock['models']})==5
    assert len({tuple(x['headerSHA256'] for x in r['shards']) for r in models})==1
    for i,x in enumerate(models[0]['shards'],1):
        assert f"| {i} | {x['fields']} | {x['json']:,} | {x['header']:,} |" in docs[0]
    table=models[0]['totals']
    for field in ['file','payload','header','json']:
        assert f"{table[field]:,}" in docs[0]
    assert set(r['elements']['BF16'] for r in models)=={7833409536}
    info=read(HERE/'model-calls-20261227.json')
    assert info['driver']==digest(HERE/'model-calls-20261227.py')
    assert info['probes']['views']==[[100,99,1,False],[101,100,1,True]]
    assert 6*5120==30720 and '30,720' in docs[2]
    triangle=extract('read-back-material',docs[1])
    times=extract('handoff-interval',docs[3])
    local=ROOT/'labs'/LAB
    inputs={}
    with TemporaryDirectory() as path:
        staging=Path(path)
        with ZipFile(bundle) as archive:
            assert archive.testzip() is None
            for name in ('star3d/__init__.py','star3d/io.py','star3d/render.py',
                         'star3d_assets/__init__.py','star3d_assets/gltf.py'):
                body=archive.read(LAB+'/'+name)
                assert body==(local/name).read_bytes()
                dest=staging/name
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(body)
                inputs[name]=digest(dest)
        result=example(staging,triangle)
        assert result==example(local,triangle)
        assert result==['expected (255, 51, 204) [0.8, 0.2]','swapped (255, 204, 51) [0.2, 0.8]']
        outputs=example(staging,times)
        assert len(outputs)==4
        for line,v in zip(outputs,[172,300,344,689],strict=True):
            assert list(map(int,line.split()))==[v]+info['probes']['overlap'][str(v)]
        assert sorted(p.relative_to(staging).as_posix() for p in staging.rglob('*') if p.is_file())==sorted(inputs)
    assert not staging.exists()
    print([len(v) for v in refs.values()],result,outputs)
    return dict(program=digest(SELF),python=sys.version.split()[0],base=BASE,docs={p:digest(ROOT/p) for p in PAGES},
                newReferences=refs,triangle=sha256(triangle.encode()).hexdigest(),timing=sha256(times.encode()).hexdigest(),
                example=result,steps=outputs,lab=inputs,archive=digest(bundle),released=True,
                headers=digest(HERE/'mimo-headers-20261227.json'),calls=digest(HERE/'model-calls-20261227.json'))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use assertions')
    report=replay(ROOT/ARCHIVE)
    with SELF.with_suffix('.json').open('x',encoding='utf8') as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write('\n')
