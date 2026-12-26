"""Run the first package from the staged site. Install only its pinned wheel in a temporary target."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile
import json
import os
import re
import subprocess
import sys
from part17_reader_zip import digest,read,write

SELF=Path(__file__).resolve()
project=import_module('unified-20261227-project')
WHEEL='transformers-4.57.6-py3-none-any.whl'
URL='https://files.pythonhosted.org/packages/03/b8/e484ef633af3887baeeb4b6ad12743363af7cce68ae51e938e00aaa0529d/transformers-4.57.6-py3-none-any.whl'
SHA='4c9e9de11333ddfe5114bc872c9f370509198acf0b87a832a0ab9458e2bd0550'
SOURCE='labs/first-four-labs/first-four-labs.zip'


def check(work):
    root,_=project.locate(work)
    build=read(work/'build.json')
    site,=work.glob('pages-*')
    pages=site/'pages'
    file=pages/SOURCE
    h=digest(file)
    assert h+'  '+SOURCE in (pages/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    assert h=='7f35bc9dd00ce785326e120944772e13e95873b6f57442b9ec5b31b0f1b4ca43'
    results=[]
    with TemporaryDirectory(dir=work,prefix='initial-') as space:
        dst=Path(space)
        lesson=dst/'first-four-labs'
        with ZipFile(file) as z:
            assert len(set(z.namelist()))==len(z.namelist())==21
            for member in z.namelist():
                assert (dst/member).resolve().is_relative_to(lesson) and not (dst/member).exists()
                path=Path(z.extract(member,dst))
                if path.suffix=='.py':
                    assert path.read_bytes()==project.git(root,'show',build['source']+':'+path.relative_to(lesson).as_posix())
        env=dict(os.environ,PYTHONPATH='',PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1',HF_HUB_OFFLINE='1',
                 HF_HOME=str(dst/'hf'),OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='')
        def execute(args):
            r=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=lesson,env=env,capture_output=True,
                             encoding='utf8',errors='replace',timeout=120)
            if r.returncode:raise RuntimeError(args[0],r.stderr[-800:])
            return r
        rows=re.findall(r'^python (labs/01-one-parameter/train[.]py .+)$',(root/'README.md').read_text('utf8'),re.M)
        assert rows==[f'labs/01-one-parameter/train.py --steps {n} --rate 0.1 --input 3' for n in (4,5)]
        for command,want in zip(rows,['5.625000','5.812500'],strict=True):
            r=execute(command.split())
            assert r.stdout.strip().endswith('= '+want)
            results.append(dict(command=command,value=want,exit=r.returncode))
        req=lesson/'labs/03-checkpoint-observer/requirements.txt'
        assert 'transformers==4.57.6' in req.read_text('utf8').splitlines()
        wheel=dst/WHEEL
        with urlopen(URL,timeout=60) as response:
            assert response.status==200 and response.geturl()==URL
            payload=response.read(11993499)
        assert len(payload)==11993498 and sha256(payload).hexdigest()==SHA
        wheel.write_bytes(payload)
        target=dst/'libs'
        execute(['-m','pip','--disable-pip-version-check','install','--no-deps','--no-index','--no-cache-dir',
                 '--no-compile','--target',str(target),str(wheel)])
        env['PYTHONPATH']=str(target)
        probe='import transformers,torch,json,sys; from pathlib import Path; assert Path(transformers.__file__).is_relative_to(Path(sys.argv[1])); print(json.dumps([transformers.__version__,torch.__version__,sys.version.split()[0]]))'
        versions=json.loads(execute(['-c',probe,str(target)]).stdout)
        assert versions[0]=='4.57.6'
        for test,num in [('02-model-budget/test_count_model',5),('03-checkpoint-observer/test_observe',3),
                         ('04-practice-audit/test_audit',12)]:
            name='labs/'+test+'.py'
            r=execute([name])
            assert f'Ran {num} tests' in r.stderr and r.stderr.strip().endswith('OK')
            results.append(dict(command=name,tests=num,exit=r.returncode))
        assert not list((dst/'hf').rglob('*.safetensors'))
    assert not dst.exists()
    result=dict(source=build['source'],manifest=build['manifest'],script=digest(SELF),archive=h,bytes=file.stat().st_size,
                calls=results,versions=versions,wheel=URL,sha256=SHA,modelDownloaded=False,temporaryReleased=True)
    write(work/'initial.json',result)
    print(versions,results,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    check(Path(sys.argv[1]).resolve(strict=True))
