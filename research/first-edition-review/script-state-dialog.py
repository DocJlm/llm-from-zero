"""Open four search hits with the keyboard and use the keyword choices on a dark touch viewport."""
from importlib import import_module
import json
from pathlib import Path
import sys
from part17_reader_zip import HERE, read, write, digest

def visit(cli,work,mode,port):
    prefix='/llm-from-zero/zh-cn/'
    site=f'http://127.0.0.1:{port}'+prefix
    plan=read(HERE/'script-state-search-cases.json')['targets'][-4:]
    checks=[[r['query'],r['target'].removeprefix(prefix)] for r in plan]
    target=work/('search-'+mode)
    target.mkdir(exist_ok=True)
    results={}
    for stem,options in [('han-titles',dict(checks=checks,work=target.as_posix())),
                         ('script-state-touch',dict(shot=(target/'tap.png').as_posix()))]:
        src=HERE/(stem+'.js')
        script=target/src.name
        script.write_text(src.read_text('utf8').replace('__CONFIG__',json.dumps(dict(root=site,**options))),encoding='utf8')
        data=import_module('kimi-sparse').exercise(cli,script)
        assert not data['errors'],data['errors']
        results[stem]=dict(script=digest(src),**data)
    cases=results['han-titles']['cases']
    assert len(cases)==12 and all(r['page']==r['width'] and r['focused'] and r['visible'] for r in cases)
    trace=results['script-state-touch']['trace']
    assert all(r['dark'] and r['coarse'] and r['overflow']==r['page']==0 for r in trace),trace
    assert [r['winner'].split()[0] for r in trace]==['MY','IF','IF','IF'] and trace[1]==trace[3]
    assert trace[1]['reply']!=trace[2]['reply']
    results.update(mode=mode,port=port,driver=digest(Path(__file__)),
                   screens={p.name:digest(p) for p in target.glob('*.png')})
    write(HERE/f'script-state-dialog-{mode}.json',results)
    print(mode,len(cases),len(trace),flush=True)

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    visit(sys.argv[1],Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]))
