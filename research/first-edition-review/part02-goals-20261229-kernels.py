"""Run collected lesson 210 tasks with the zip's pinned dependencies in fresh kernels."""
from importlib import import_module
from importlib.metadata import version
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import subprocess
import sys

import nbformat
from nbclient import NotebookClient

cases=import_module('part02-goals-20261229-cases')
labs=import_module('part02-labs')
ROOT=cases.ROOT
ENTRY='docs/public/labs/notebook-state/notebook-state.zip'


def extra(project,work):
    nb=nbformat.read(project/'labs/06-notebook-state/practice-notebook.ipynb',as_version=4)
    cells=[c for c in nb.cells if c.cell_type=='code']
    assert len(cells)==10
    more=[cases.listing(210,x) for x in ['marks = [8, 6]','marks.append(10)','print(sum(marks)']]
    spec=work/'jupyter/kernels/book-review'
    spec.mkdir(parents=True)
    (spec/'kernel.json').write_text(json.dumps(dict(argv=[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
         display_name='Practice',language='python')),'utf8')
    os.environ.update(JUPYTER_PATH=str(spec.parents[1]),IPYTHONDIR=str(work/'ipython'),JUPYTER_RUNTIME_DIR=str(work/'runtime'))
    def execute(code):
        trial=nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(s) for s in code])
        NotebookClient(trial,kernel_name='book-review',allow_errors=True,timeout=90).execute(cwd=str(project))
        return trial.cells
    missing=execute([cells[1].source])[0].outputs
    assert len(missing)==1 and missing[0].ename=='NameError' and 'correct' in missing[0].evalue
    order=[1,2,3,4,2,1,2,5,6,6]
    repeated=execute([cells[n-1].source for n in order]+[cases.listing(210,'print(sys.executable)')])
    out=[labs.streams(c).strip() for c in repeated]
    assert list(map(Path,out[-1].splitlines()))==[Path(sys.executable),project]
    assert [out[k].split()[-1] for k in (1,2,3,4,6,8,9)]==['0.8','0.8','0.9','0.9','0.8','1','2']
    histories=[]
    for path,expected in [('ABBC','8.5'),('ACBC','8.0')]:
        trial=execute([more['ABC'.index(k)] for k in path])
        latest=[max(c.execution_count for key,c in zip(path,trial) if key==k) for k in 'ABC']
        values=[labs.streams(c).strip() for c in trial]
        assert latest==[1,3,4] and values[-1]==expected
        histories.append(dict(path=path,last=latest,printed=values))
    return dict(markdown=sum(c.cell_type=='markdown' for c in nb.cells),uninitialized=missing[0].ename,
                interpreterAndCwd=True,order=order,outputs=out[:-1],histories=histories)


def main():
    os.environ.pop('PYTHONPATH',None)
    raw=subprocess.check_output(['git','show','HEAD:'+ENTRY],cwd=ROOT)
    assert sha256(raw).hexdigest()=='d6dbc45e766afbc9e268263c35efcc93b615ba53cb1a92189525c061fcbf4dd1'
    with TemporaryDirectory(prefix='两次记录 ') as name:
        work=Path(name)
        path=work/'notebook-state.zip'
        path.write_bytes(raw)
        with ZipFile(path) as bundle:
            assert bundle.testzip() is None
            bundle.extractall(work)
        project=work/'notebook-state'
        req=(project/'labs/06-notebook-state/requirements.txt').read_text('utf8')
        pinned=dict(x.split('==') for x in req.splitlines() if x)
        assert len(pinned)==5 and all(version(k)==v for k,v in pinned.items())
        report=labs.run(path)
        assert any('Ran 12 tests' in x for x in report['packaged_tests']),report['packaged_tests']
        report['pinned']=pinned
        report['added']=extra(project,work)
        print(report['packaged_tests'],report['added']['histories'],flush=True)
    assert not Path(name).exists()
    return report


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    result=main()
    if '--record' in sys.argv:
        Path(__file__).with_suffix('.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
