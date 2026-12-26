"""Recheck two reviewed Python class bodies with local functions in place of a real service."""
import ast
import asyncio
import concurrent.futures
from contextlib import redirect_stdout
from hashlib import sha1,sha256
from io import StringIO
import json
from pathlib import Path
import platform
import threading
from typing import Any, Callable, Dict, List, Optional
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
WORK=ROOT/'.references/flash-branches-20261226'
FIXED=ROOT/'.references/datawhalechina/hello-agents'
WHEEL='hello_agents-0.1.1-py3-none-any.whl'
PINS={
    'registry':'2b98ce68186e32cb056d84fe5028ddcfee564d02cacade5cf1d7306fec8f4fdc',
    'async_executor':'2d242d910d971b22a90ab3af200c504975a6f57eb5e3e2538ee4a88bfdd14152'
}
CHAPTERS={
    'docs/chapter7/第七章 构建你的Agent框架.md':'031a90a38e90a8b8240acede69fdf646b4dc4bd3',
    'docs/chapter7/Chapter7-Building-Your-Agent-Framework.md':'74f128250fab567f30aec783eaf4c7e986b0be79',
    'docs/chapter9/第九章 上下文工程.md':'311817b07ade3e3806a14be573da5414e7c08f98'
}


def digest(raw):
    return sha256(raw).hexdigest()


def class_only(code, name, namespace):
    # Only the selected definitions at the exact reviewed digests. No module initializers.
    target,=[node for node in ast.parse(code).body if isinstance(node,ast.ClassDef) and node.name==name]
    assert not any(isinstance(node,(ast.Import,ast.ImportFrom)) for node in ast.walk(target))
    unit=ast.Module(body=[target],type_ignores=[])
    local={**namespace}
    exec(compile(unit,'<reviewed class>','exec'),local)
    return local[name]


def sources():
    journal=json.loads((ROOT/'research/manifests/datawhalechina--hello-agents.json').read_bytes())
    assert journal['commit']=='b4aca1af44b7a492b4bfdec5aa100d556c65db54'
    rows={r['path']:r for r in journal['files']}
    chapters=[]
    for path,expected in CHAPTERS.items():
        raw=(FIXED/path).read_bytes()
        assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==expected==rows[path]['blob_sha']
        chapters.append(raw.decode('utf8').splitlines())
    chinese,english,ninth=chapters
    assert 'hello-agents==0.1.1' in chinese[100] and 'AsyncToolExecutor' in chinese[2192]
    assert '任务依赖管理' in ninth[2805]
    original=chinese[2076:2116]
    translated=english[2026:2066]
    changes=[2077+i for i,(a,b) in enumerate(zip(original,translated,strict=True)) if a!=b]
    assert all(chinese[i-1].strip().startswith(('"""','print(','#')) for i in changes)
    raw=(WORK/WHEEL).read_bytes()
    assert digest(raw)=='2d81ddd9675e486bf436285d84dc6671950c8d15022d1d79cf44c36ae3701fd5'
    release=json.loads((WORK/'hello-agents-011.json').read_bytes())
    link,=[r for r in release['urls'] if r['filename']==WHEEL]
    assert link['digests']['sha256']==digest(raw) and link['size']==len(raw)
    with ZipFile(WORK/WHEEL) as archive:
        selected={key:archive.read(f'hello_agents/tools/{key}.py') for key in PINS}
        assert {k:digest(v) for k,v in selected.items()}==PINS
    # Only annotations for object tools require a stand-in. All exercised tools are functions.
    ns=dict(asyncio=asyncio,concurrent=concurrent,Dict=Dict,Any=Any,List=List,
            Callable=Callable,Optional=Optional,Tool=object)
    registry=class_only(selected['registry'],'ToolRegistry',ns)
    ns['ToolRegistry']=registry
    tutorial=class_only('\n'.join(original),'AsyncToolExecutor',ns)
    released=class_only(selected['async_executor'],'AsyncToolExecutor',ns)
    inputs=dict(commit=journal['commit'],chapters=CHAPTERS,translation_changes=changes,
                wheel=WHEEL,bytes=len(raw),digest=digest(raw),files=PINS,
                date=link['upload_time_iso_8601'],declared_license=release['info']['license'])
    return registry,tutorial,released,inputs


async def trace(registry,executor):
    """Block the first operation until the loop has observed the initial submission count."""
    first=threading.Event()
    go=threading.Event()
    sequence=[]
    initial=[]
    calls=[]
    loop=asyncio.get_running_loop()
    tools=registry()

    def lookup(name):
        sequence.append('start-'+name)
        if name=='B':
            first.set()
            if not go.wait(10):
                raise RuntimeError('first task did not get a release signal')
        else:
            if not first.wait(10):
                raise RuntimeError('no first task')
            sequence.append('end-C')
            go.set()
            return name
        sequence.append('end-B')
        return name

    tools.register_function('lookup','two independent reads',lookup)
    ex=executor(tools,max_workers=2)
    original=ex.executor.submit

    def observe():
        initial.append(len(calls))
        if len(calls)==1:
            go.set()

    def submit(fn,*args,**kwargs):
        calls.append(len(calls)+1)
        if len(calls)==1:
            loop.call_soon(observe)
        return original(fn,*args,**kwargs)

    ex.executor.submit=submit
    try:
        results=await ex.execute_tools_parallel([dict(tool_name='lookup',input_data=n) for n in 'BC'])
    finally:
        go.set()
        ex.executor.shutdown(wait=True)
    names=[r if isinstance(r,str) else r['result'] for r in results]
    assert calls==[1,2] and names==['B','C']
    assert len(sequence)==4 and len(initial)==1
    overlap=sequence.index('start-C')<sequence.index('end-B')
    return dict(initial=initial[0],overlap=overlap,first_done=sequence[2 if overlap else 1],returned=names)


async def statuses(registry,executor):
    tools=registry()
    tools.register_function('zero','valid',lambda x:'0')
    def missing(value):
        raise ValueError('local fixture absent')
    tools.register_function('bad','fails',missing)
    ex=executor(tools,max_workers=2)
    try:
        rows=await ex.execute_tools_parallel([dict(tool_name=k,input_data='x') for k in ['zero','bad','absent','']])
    finally:
        ex.close()
    assert [r['task_id'] for r in rows]==[0,1,2]
    assert [r['status'] for r in rows]==['success']*3
    assert rows[0]['result']=='0' and 'local fixture absent' in rows[1]['result']
    assert 'absent' in rows[2]['result'] and rows[2]['result'].startswith('错误')
    return dict(requested=4,returned_ids=[0,1,2],status_success=3,expected_numeric=1)


async def run():
    registry,chapter,wheel,inputs=sources()
    report={}
    for kind,executor in [('chapter',chapter),('wheel',wheel)]:
        runs=[await trace(registry,executor) for _ in range(12)]
        assert all(x==runs[0] for x in runs)
        assert runs[0]['initial']==(2 if kind=='chapter' else 1)
        assert runs[0]['overlap']==(kind=='chapter')
        report[kind]=dict(repeats=len(runs),**runs[0])
    return dict(driver=digest(SELF.read_bytes()),python=platform.python_version(),inputs=inputs,
                observation=report,failed=await statuses(registry,wheel))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    with redirect_stdout(StringIO()):
        result=asyncio.run(run())
    print(json.dumps(result,indent=2,ensure_ascii=False))
