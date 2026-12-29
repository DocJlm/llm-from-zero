"""Rebuild both math downloads in memory, then run the actual Git bytes in temporary directories."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import re
import subprocess
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
basic=import_module('math-reader-bundle')
deep=import_module('deeper-math-pack')


def read_archive(rel):
    path=ROOT/rel
    raw=subprocess.check_output(['git','show','HEAD:'+rel],cwd=ROOT)
    if path.exists():
        assert path.read_bytes()==raw
    digest=sha256(raw).hexdigest()
    assert digest+'  '+rel.removeprefix('docs/public/') in (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8')
    return raw


def unpack(tmp,source,materials,encode):
    prior=json.loads((HERE/source).read_bytes())
    raw=read_archive(prior['file'])
    assert prior['numpy']==np.__version__
    assert encode(materials())==raw and sha256(raw).hexdigest()==prior['sha256'],source
    folder=tmp/Path(prior['file']).stem
    with ZipFile(BytesIO(raw)) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist())==len(prior['members'])
        archive.extractall(tmp)
    for name,digest in prior['members'].items():
        assert sha256((folder/name).read_bytes()).hexdigest()==digest,name
    return folder,prior


def run(work):
    folder,first=unpack(work,'math-reader-bundle.json',basic.materials,basic.pack)
    second,extra=unpack(work,'deeper-math-pack.json',deep.materials,deep.archive)
    print('exact archives:',len(first['members']),len(extra['members']),flush=True)
    results=[]
    for saved in first['commands']:
        args=saved['args']
        result=basic.execute(folder,args)
        assert saved['stdout']==result.stdout,args
        tests=0
        if 'tests' in saved:
            tests=int(re.search(r'Ran (\d+) tests?',result.stderr)[1])
            assert tests==saved['tests'] and result.stderr.strip().endswith('OK')
        results.append(dict(args=args,tests=tests,stdoutMatched=True))
    assert len(results)==20 and sum(r['tests'] for r in results)==108
    grid='labs/10-evaluation/split_grid.py'
    rows=json.loads(basic.execute(folder,[grid,'--json']).stdout)
    assert rows==first['cases'] and len(rows)==70
    for invalid in first['invalid_cli']:
        assert not basic.execute(folder,[grid,'--case',invalid],2).stdout
    print('20 commands, 108 tests, 70 splits',flush=True)
    tasks=import_module('classifier-readback')
    runs=[tasks.replay(folder/'labs/09-classification',mode) for mode in ['binary','multiclass']]
    beta=import_module('beta-counts')
    beta.SCRIPT=second/deep.BETA
    integrals=beta.check()
    pca=deep.check_pca(second)
    em=deep.check_em(second)
    assert integrals['cases']==93
    return dict(python=sys.version.split()[0],numpy=np.__version__,packages=[
        dict(file=p['file'],sha256=p['sha256'],members=len(p['members']),bytes=p['bytes']) for p in [first,extra]],
        commands=results,splits=len(rows),invalid=first['invalid_cli'],classifiers=runs,posterior=integrals,
        projections={k:dict(singular=v['singular_values'],error=v['mean_squared_distance'],rank=v['centered_rank'])
                     for k,v in pca.items()},
        fits={k:{key:v[key] for key in ('iterations','stop','weights','means','variances')} for k,v in em['cases'].items()},
        step=em['one_step']['stop'],kkt=em['kkt'])


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='数学 验证 ') as name:
        result=run(Path(name))
    assert not Path(name).exists()
    print(result['projections'],result['kkt'],'released')
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
