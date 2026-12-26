"""Run the three fixed example cells repeatedly, without copying any upstream notebook."""
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import json
import os
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
SOURCES=['marks = [8, 6]', 'marks.append(10)', 'print(sum(marks) / len(marks))']
ORDERS=['ABC','ABBC','ACBC','ABCB','CBAC','ABBAC','ABBBBC']


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run_order(order):
    import nbformat
    from nbclient import NotebookClient
    cells=[nbformat.v4.new_code_cell(text) for text in SOURCES]
    nb=nbformat.v4.new_notebook(cells=cells)
    nbformat.validate(nb)
    trace=[]
    client=NotebookClient(nb,kernel_name='marks-test',timeout=45,allow_errors=True)
    with client.setup_kernel(cwd=str(Path.cwd())):
        for number,letter in enumerate(order,1):
            i='ABC'.index(letter)
            cell=nb.cells[i]
            client.execute_cell(cell,i,store_history=True)
            assert cell.execution_count==number
            results=[]
            for out in cell.outputs:
                if out.output_type=='stream':
                    assert out.name=='stdout'
                    results.append(out.text.strip())
                else:
                    assert out.output_type=='error' and out.ename=='NameError' and 'marks' in out.evalue
                    results.append(out.ename)
            assert len(results)<=1
            trace.append(dict(cell=letter,execution=number,output=results[0] if results else None))
        visible=[row.execution_count for row in nb.cells]
        display=[]
        for row in nb.cells:
            assert len(row.outputs)<=1
            if not row.outputs:
                display.append(None)
            elif row.outputs[0].output_type=='error':
                display.append(row.outputs[0].ename)
            else:
                display.append(row.outputs[0].text.strip())
        # Query the kernel only after taking the final snapshot of the visible cells.
        nb.cells.append(nbformat.v4.new_code_cell('print(marks)'))
        client.execute_cell(nb.cells[3],3,store_history=True)
        state=json.loads(nb.cells[3].outputs[0].text)
    return dict(order=order,steps=trace,counts=visible,display=display,marks=state)


def verify_workbook(start):
    from nbclient import NotebookClient
    import nbformat
    zip_path=ROOT/'docs/public/labs/notebook-state/notebook-state.zip'
    if digest(zip_path)!='d6dbc45e766afbc9e268263c35efcc93b615ba53cb1a92189525c061fcbf4dd1':
        raise ValueError('Lab06 download changed since source review')
    with ZipFile(zip_path) as z:
        assert z.testzip() is None
        assert all((start/p).resolve().is_relative_to(start) for p in z.namelist())
        for p in z.namelist():
            name=p.removeprefix('notebook-state/')
            if name.startswith('labs/'):
                assert z.read(p)==(ROOT/name).read_bytes()
        z.extractall(start)
    book=start/'notebook-state/labs/06-notebook-state/practice-notebook.ipynb'
    nb=nbformat.read(book,as_version=4)
    nbformat.validate(nb)
    cells=[c for c in nb.cells if c.cell_type=='code']
    def lines(cell):
        assert all(o.output_type=='stream' and o.name=='stdout' for o in cell.outputs)
        return ''.join(o.text for o in cell.outputs)
    existing=[lines(c) for c in cells]
    for c in cells:
        c.outputs=[]
        c.execution_count=None
    NotebookClient(nb,kernel_name='marks-test',timeout=45).execute(cwd=str(book.parent))
    assert [lines(c) for c in cells]==existing
    assert [c.execution_count for c in cells]==list(range(1,11))
    return dict(archive=digest(zip_path),notebook=digest(book),matched=len(cells))


def main():
    required=ROOT/'labs/06-notebook-state/requirements.txt'
    pins=dict(line.split('==') for line in required.read_text('utf8').splitlines() if '==' in line)
    actual={p:version(p) for p in ['nbformat','nbclient','ipykernel','jupyter_client']}
    assert all(actual[k]==pins[k] for k in ('nbformat','nbclient','ipykernel'))
    with TemporaryDirectory(prefix='pupil-cells-') as path:
        home=Path(path).resolve()
        os.environ.update(IPYTHONDIR=str(home/'ipython'),JUPYTER_PATH=str(home/'data'),
                          JUPYTER_CONFIG_DIR=str(home/'config'),JUPYTER_RUNTIME_DIR=str(home/'runtime'),
                          PYTHONDONTWRITEBYTECODE='1')
        spec=home/'data/kernels/marks-test'
        spec.mkdir(parents=True)
        (spec/'kernel.json').write_text(json.dumps(dict(
            argv=[sys.executable,'-B','-m','ipykernel_launcher','-f','{connection_file}'],
            display_name='Marks check',language='python')),'utf8')
        cwd=Path.cwd()
        try:
            os.chdir(home)
            results={order:run_order(order) for order in ORDERS}
            for k,v in results.items():
                print(k,v['counts'],v['display'],v['marks'],flush=True)
            assert results['ABBC']['counts']==results['ACBC']['counts']==[1,3,4]
            assert results['ABBC']['display']==[None,None,'8.5']
            assert results['ACBC']['display']==[None,None,'8.0']
            assert results['ABCB']['display']==[None,None,'8.0'] and results['ABCB']['marks']==[8,6,10,10]
            assert results['CBAC']['display']==[None,'NameError','7.0']
            assert results['ABBAC']['display']==[None,None,'7.0']
            workbook=verify_workbook(home)
            print('Matched packaged notebook cells',workbook['matched'],flush=True)
        finally:
            os.chdir(cwd)
    assert not home.exists()
    result=dict(python=sys.version.split()[0],versions=actual,program=digest(SELF),dependencies=digest(required),
                sources=SOURCES,measurements=results,workbook=workbook)
    SELF.with_suffix('.json').write_bytes(json.dumps(result,ensure_ascii=False,indent=2).encode()+b'\n')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Run with assertions.')
    main()
