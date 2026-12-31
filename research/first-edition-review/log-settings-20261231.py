"""Run only the three identified book snippets, in fresh Python processes and disposable kernels."""
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import platform
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PAGES=ROOT/'docs/zh-cn/course/02-computer-python'
OUT=Path(__file__).with_suffix('.json')
LESSONS=['functions-and-dictionaries','exceptions-and-debugging','notebooks-and-scripts']


def sha(raw):
    return sha256(raw).hexdigest()


def read(name):
    return json.loads((HERE/name).read_bytes())


def sources():
    old=read('part02-goals-20261229-site.json')['inputs']
    pages={}
    for lesson in LESSONS:
        f=PAGES/(lesson+'.md')
        key=f.relative_to(ROOT).as_posix()
        content=f.read_text('utf8')
        pages[key]=sha(f.read_bytes())
        if lesson==LESSONS[1]:
            content=trim(content,'first-log-setting','[第 204 节的纯函数例子]')
        if lesson==LESSONS[2]:
            content=trim(content,'log-in-kernel','## Notebook 里用的是哪一个 Python')
        assert sha(content.encode())==old[key]
    def pick(lesson,marker):
        source=(PAGES/(lesson+'.md')).read_text('utf8')
        candidates=re.findall(r'^(\x60{3}|~{3})python\n(.*?)^\1[ \t]*$',source,re.M|re.S)
        code,=[text for fence,text in candidates if marker in text]
        return code
    tools=pick(LESSONS[0],'def validate_records(')
    report=pick(LESSONS[1],'logger.info(')
    warning=pick(LESSONS[1],'format="先设置')
    assert [sha(v.encode()) for v in (tools,report,warning)]==[
        'adfa82b56d75b6dc04a85f5db16f06d78b3cb9d69c3d9bd9a98e285d59a3a8cd',
        'ef4057fe46d6632dbd39af0b3e72c9ff74084a0e8b700ade4823c1dd1430b00f',
        'ad624c06e3ac2cfefbc13ae6ed780da0ad144b587d4bb560715e890ea18234ec']
    info,=[v for v in report.splitlines(keepends=True) if v.startswith('logging.basicConfig(')]
    variants={'I':report, 'WI':report.replace(info,warning+info),'IW':report.replace(info,info+warning)}
    return tools,variants,pages


def trim(text,anchor,after):
    line,=re.findall(r'^### .+?\{#'+anchor+r'\}$',text,re.M)
    assert text.count(after)==1
    return text[:text.index(line)]+text[text.index(after):]


def inspect(stdout,stderr,first,learner):
    obj=json.loads(stdout)
    found=learner=='小林'
    assert obj['record_count']==int(found) and obj['accuracy']==(.8 if found else None)
    expected=['INFO 输入通过校验，共 2 条','INFO 筛选命中 1 条' if found else 'WARNING 筛选命中 0 条']
    if first=='W':
        expected=[] if found else ['先设置 WARNING 筛选命中 0 条']
    assert stderr.splitlines()==expected,(first,stderr.splitlines())
    assert not any(w in stderr for w in ('小齐','小周','小林','r001','r002'))
    return dict(report=obj,events=expected)


def scripts(work,variants):
    data={}
    script=work/'two_settings.py'
    for learner in ('小齐','小林'):
        for trace,code in variants.items():
            script.write_bytes(code.replace('wanted = "小齐"',f'wanted = "{learner}"').encode())
            r=subprocess.run([sys.executable,'-B','-S','-X','utf8',script.name],cwd=work,capture_output=True,
                             encoding='utf8',timeout=35,check=True)
            data[learner+'-'+trace]=inspect(r.stdout,r.stderr,trace[0],learner)
        assert len({json.dumps(data[learner+'-'+k]['report'],sort_keys=True) for k in variants})==1
    return data


def kernel_tests(work,variants,samples):
    import nbformat
    from nbclient import NotebookClient
    req=dict(line.split('==') for line in (ROOT/'labs/06-notebook-state/requirements.txt').read_text().splitlines() if line)
    env={name:version(name) for name in ('nbclient','nbformat','ipykernel')}
    assert all(req[k]==v for k,v in env.items())
    spec=work/'jupyter/kernels/log-state'
    spec.mkdir(parents=True)
    (spec/'kernel.json').write_text(json.dumps(dict(argv=[sys.executable,'-B','-X','utf8','-m',
        'ipykernel_launcher','-f','{connection_file}'],display_name='Log state',language='python')),'utf8')
    os.environ.update(JUPYTER_PATH=str(spec.parents[1]),IPYTHONDIR=str(work/'ipython'),
                      JUPYTER_RUNTIME_DIR=str(work/'runtime'),JUPYTER_CONFIG_DIR=str(work/'config'))
    counter='import logging\nprint(len(logging.getLogger().handlers))'
    def output(cell,stream):
        assert all(o.output_type=='stream' for o in cell.outputs)
        return ''.join(o.text for o in cell.outputs if o.name==stream)
    runs=[]
    for sequence in (['WI','I'],['I'],['I','WI']):
        code=[counter]
        for key in sequence:code.extend([variants[key],counter])
        notebook=nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(c) for c in code])
        client=NotebookClient(notebook,kernel_name='log-state',timeout=90,allow_errors=False)
        client.execute(cwd=str(work))
        cells=notebook.cells
        counts=[int(output(cell,'stdout').strip()) for cell in cells[::2]]
        assert counts==[0]+[1]*len(sequence),counts
        observations=[inspect(output(cell,'stdout'),output(cell,'stderr'),sequence[0][0],'小齐') for cell in cells[1::2]]
        assert all(item==samples['小齐-'+sequence[0]] for item in observations)
        runs.append(dict(order=sequence,handlerCounts=counts,outputs=observations))
    return dict(packages=env,runs=runs)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    os.environ.pop('PYTHONPATH',None)
    os.environ['PYTHONNOUSERSITE']='1'
    tools,variants,pages=sources()
    with TemporaryDirectory(prefix='report-log-') as temp:
        project=Path(temp)
        (project/'practice_tools.py').write_bytes(tools.encode())
        data=scripts(project,variants)
        print('fresh processes',len(data),flush=True)
        kernels=kernel_tests(project,variants,data) if '--kernels' in sys.argv else None
    assert not project.exists()
    report=dict(program=sha(Path(__file__).read_bytes()),pages=pages,released=True,
                steps={k:sha(v.encode()) for k,v in variants.items()},scripts=data)
    if '--record' in sys.argv:
        assert kernels
        with OUT.open('x',encoding='utf8',newline='\n') as out:
            json.dump(dict(**report,python=platform.python_version(),kernels=kernels),out,indent=2,ensure_ascii=False)
            out.write('\n')
    saved=json.loads(OUT.read_bytes())
    assert all(saved[k]==v for k,v in report.items())
    if kernels:assert saved['kernels']==kernels
    print('matched',len(data),len(kernels['runs']) if kernels else 0)
