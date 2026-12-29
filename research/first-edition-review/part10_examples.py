"""Load reviewed examples from the adaptation lessons and check their source ZIPs."""
from contextlib import redirect_stdout
from importlib import import_module
from io import StringIO
import json
from pathlib import Path
import re
import sys

replay=import_module('part10-replay-20261229')
ROOT,SHA=replay.ROOT,replay.sha


def inputs(labs):
    old,files=replay.frozen()
    replay.verify(json.loads(replay.OUT.read_bytes()),old)
    for name in labs:
        for k,v in files.items():
            if k.startswith(name+'/') and k.endswith('.py'):
                assert (ROOT/k).read_bytes()==v,k
    return files


def examples(pages,inspect):
    result=[]
    for number,page in pages.items():
        blocks=re.findall(r'^(?:```|~~~)python\n(.*?)^(?:```|~~~)',page.read_text('utf8'),re.M|re.S)
        for idx,code in enumerate(blocks):
            buf=StringIO()
            scope={}
            with redirect_stdout(buf):
                exec(compile(code,page.name,'exec'),scope)
            out=buf.getvalue().splitlines()
            inspect(number,idx,scope,out)
            result.append(dict(lesson=number,block=idx,source=SHA(code.encode()),stdout=out))
    return result


def finish(script,pages,widget,board,runs,**extra):
    import torch
    out=script.with_suffix('.json')
    widget=ROOT/widget
    assert __debug__ and sys.version_info[:3]==(3,12,10) and torch.__version__=='2.8.0+cpu'
    assert len(runs)>0
    archive=dict(path=replay.BUNDLE,bytes=len(replay.git('show','HEAD:'+replay.BUNDLE)),sha256=replay.LOCK)
    result=dict(driver=SHA(script.read_bytes()),python=sys.version.split()[0],torch=str(torch.__version__),
                pages={p.relative_to(ROOT).as_posix():SHA(p.read_bytes()) for p in pages.values()},
                archive=archive,cases=board,listings=runs,inMemory=True,**extra)
    if '--record' in sys.argv:
        assert not out.exists() and not widget.exists()
        for target,obj in [(widget,board),(out,result)]:
            with target.open('x',encoding='utf8',newline='\n') as f:
                f.write(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
    assert result==json.loads(out.read_bytes()) and board==json.loads(widget.read_bytes())
