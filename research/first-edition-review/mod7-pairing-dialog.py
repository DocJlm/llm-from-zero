"""Check the pairing exercise with touch, large text and the actual search dialog."""
from pathlib import Path
from importlib import import_module
import json
import sys
from part17_reader_zip import HERE,digest,read,write

def visit(cli,folder,mode,port):
    folder.mkdir(exist_ok=True)
    base='/llm-from-zero/zh-cn/'
    site=f'http://127.0.0.1:{port}'+base
    plan=read(HERE/'mod7-pairing-search-cases.json')['targets'][-4:]
    checks=[[r['query'],r['target'].removeprefix(base)] for r in plan]
    out=dict(mode=mode,port=port,driver=digest(Path(__file__)))
    for name,opts in [('mod7-pairing-touch',dict(shot=(folder/'tap.png').as_posix())),
                      ('han-titles',dict(checks=checks,work=folder.as_posix()))]:
        src=HERE/(name+'.js')
        test=folder/src.name
        test.write_text(src.read_text('utf8').replace('__CONFIG__',json.dumps(dict(root=site,**opts))),encoding='utf8')
        data=import_module('kimi-sparse').exercise(cli,test)
        assert not data['errors'],data['errors']
        out[name]=dict(script=digest(src),**data)
    write(folder/'events.json',out)
    trace=out['mod7-pairing-touch']['trace']
    assert len(trace)==5 and all(t['dark'] and t['coarse'] and max(t['overflow'])<=1 for t in trace),trace
    assert trace[0]['seed37']==['37','5','6','两边都对'] and trace[1]['seed37']==['37','6','5','两边都错']
    assert trace[2]['score'] is None and not trace[2]['inverted'] and trace[2]['index']=='4'
    assert trace[3]['score']==trace[4]['score'] and '0 次两边都对' in trace[4]['score']
    assert float(trace[4]['textSize'][:-2])>float(trace[3]['textSize'][:-2])
    cases=out['han-titles']['cases']
    assert len(cases)==12 and all(r['visible'] and r['focused'] and r['page']==r['width'] for r in cases)
    out['screens']={p.name:digest(p) for p in folder.glob('*.png')}
    write(HERE/f'mod7-pairing-dialog-{mode}.json',out)
    print(mode,len(cases),trace[3]['textSize'],trace[4]['textSize'])

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    visit(sys.argv[1],Path(sys.argv[2])/('search-'+sys.argv[3]),sys.argv[3],int(sys.argv[4]))
