"""Run the delivered eighth-part experiments in an extracted copy, then compare generated results."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def run(exe, script, cwd, *args):
    cmd=[str(exe),'-B','-X','utf8',str(script),*map(str,args)]
    result=subprocess.run(cmd,cwd=cwd,capture_output=True,encoding='utf8',timeout=600,
                          env=dict(os.environ,PYTHONIOENCODING='utf8',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1'))
    if result.returncode:
        raise RuntimeError(f'{script.name}: {result.stderr[-1400:]}')
    return result


def verify_files(bundle, archive):
    assert sha256(archive.read_bytes()).hexdigest()==bundle['sha256']
    with ZipFile(archive) as z:
        assert z.testzip() is None
        actual={n.partition('/')[2]:sha256(z.read(n)).hexdigest() for n in z.namelist()}
        assert actual==bundle['members']


def replay(folder, other_python):
    setup=[('34-data-pipeline','pipeline','formal-20260920'),('37-data-mixture-packing','mixture_packing','cpu-float64-20260920'),
           ('39-pretraining-stability','stability','cpu-two-backends-20260920')]
    labs=[]
    for name,script,reference in setup:
        lab=folder/'labs'/name
        expected=lab/'outputs'/reference
        fresh=folder/('本次 '+name)
        checker=run(sys.executable,lab/'check_examples.py',folder)
        count=re.search(r'Ran (\d+) tests?',checker.stderr)
        if count:
            assert checker.stderr.strip().endswith('OK')
            checks=int(count[1])
        else:
            checked=json.loads(checker.stdout)
            checks=checked['checks']
            assert checks==len(checked['passed']) and checks>0
        run(sys.executable,lab/(script+'.py'),folder,'--output',fresh)
        archived=read(expected/'report.json')
        observed=read(fresh/'report.json')
        assert observed==archived,(name,[k for k in set(archived)|set(observed) if archived.get(k)!=observed.get(k)])
        verified=json.loads(run(sys.executable,lab/'verify_saved.py',folder).stdout)
        result=dict(lab=name,tests=checks,report_fields_equal=sorted(observed),verified=verified)
        if name.startswith('34'):
            oracle=json.loads(run(sys.executable,lab/'oracle_review.py',folder).stdout)
            assert oracle==read(lab/'outputs/formal-20260920-oracle-review.json')
            result.update(split_counts=observed['split_counts'],decisions=observed['counts'],
                          manual_errors=oracle,python_comparison=json.loads(run(other_python,lab/'verify_saved.py',folder).stdout))
        else:
            result['fresh_verify']=json.loads(run(sys.executable,lab/'verify_saved.py',folder,'--run',fresh).stdout)
        if name.startswith('37'):
            pack=observed['packing']
            result['packing']={k:pack[k] for k in ('valid_targets','packed_slots','padded_slots','packed_mean_loss',
                                                   'correct_gradient_max_difference','wrong_gradient_max_difference')}
        if name.startswith('39'):
            result['branches']=[dict(backend=r['backend'],run=r['run'],steps=len(r['history']),
                                     old=r['last_evaluation']['old_development']['mean_nll'],
                                     new=r['last_evaluation']['new_development']['mean_nll'],
                                     presentations=r['trained_target_presentations']) for r in observed['runs']]
        labs.append(result)
    return labs


def listings(folder):
    results=[]
    for page in sorted((ROOT/'docs/zh-cn/course/08-data-pretraining').glob('*.md')):
        raw=page.read_text('utf8')
        number=int(re.search(r'^order: (\d+)$',raw,re.M)[1])
        runs=[]
        for i,(lang,code) in enumerate(re.findall(r'^`{3}([^\n]*)\n(.*?)^`{3}',raw,re.M|re.S)):
            if lang=='python':
                p=folder/f'lesson-{number}-{i}.py'
                p.write_text(code,encoding='utf8')
                result=run(sys.executable,p,folder)
                runs.append(dict(block=i,stdout=result.stdout.strip(),stderr=result.stderr.strip()))
        results.append(dict(number=number,source_sha256=sha256(page.read_bytes()).hexdigest(),runs=runs))
    return sorted(results,key=lambda r:r['number'])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('archive',type=Path)
    parser.add_argument('--other-python',type=Path,required=True)
    args=parser.parse_args()
    bundle=read(HERE/'part08-bundle.json')
    verify_files(bundle,args.archive)
    with TemporaryDirectory() as temp, ZipFile(args.archive) as z:
        z.extractall(temp)
        folder=Path(temp)/'data-pretraining'
        labs=replay(folder,args.other_python)
        pages=listings(folder)
    result=dict(archive_sha256=bundle['sha256'],python=sys.version.split()[0],labs=labs,pages=pages)
    (HERE/'part08-replay.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print([(r['lab'],r['tests']) for r in labs],sum(len(r['runs']) for r in pages))
