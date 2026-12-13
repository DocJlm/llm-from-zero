"""Check Lab202, the two catalogs, and downloads in one local production subset."""
from pathlib import Path
from importlib import import_module
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REVISION = '9d0eadd91e4cd44ad927bdeb150cb0ff943527ae'


def read(file):
    return json.loads(file.read_bytes())


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def verify(work, kind, port, cli):
    assert kind in ['normal','pages']
    build = read(work/(kind+'.json'))
    assert build['revision']==REVISION and build['driver']==sha(HERE/'attention-preview.mjs')
    assert not any(build[k] for k in ('completeSite','deployable','uploaded'))
    for name,value in build['hashes'].items():
        assert sha(work/kind/name)==value
    lab = ROOT/'labs/202-graph-paths'
    record = read(HERE/'graph-paths-package.json')
    assert build['hashes']['labs/graph-paths/graph-paths.zip']==record['sha256']
    checks = read(HERE/'graph-paths-search-cases.json')['targets'][-4:]
    searches = [[item['query'],item['target'].split('#')[1]] for item in checks]
    cases = read(lab/'observed.json')
    options = dict(base=f'http://127.0.0.1:{int(port)}/llm-from-zero/',kind=kind,work=work.as_posix(),
                   commands='\n'.join(case['line'] for case in record['commands']),
                   graph=read(lab/'cards.json'),cases=cases,searches=searches,sha=record['sha256'])
    template = HERE/'graph-paths-ui.js'
    driver = work/(kind+'-run.js')
    driver.write_text(template.read_text('utf8').replace('__CONFIG__',json.dumps(options)),encoding='utf8')
    result = import_module('kimi-sparse').exercise(cli,driver)
    assert not result['errors'],result
    assert [r['width'] for r in result['outcomes']]==[320,1280]
    for r in result['outcomes']:
        assert r['settings']==len(cases)==16 and len(r['entries'])==3 and r['ranks']==[1]*4
        assert r['paths']==sum(len(ref['candidates']) for ref in cases)
        r['screens'] = {name:sha(work/name) for name in r['saved']}
        r['download'] = sha(work/(kind+'-'+str(r['width'])+'.zip'))
        assert r['download']==record['sha256']
    print(result)
    report = dict(build=build,driver=sha(template),result=result)
    dest = HERE/f'graph-paths-reflow-{kind}.json'
    dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve(),*sys.argv[2:])
