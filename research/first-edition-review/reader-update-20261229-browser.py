"""Run the browser scenarios against one existing, hashed local reader bundle."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

site=import_module('reader-update-20261229-site')
legacy=import_module('reader-standalone-20261228-browser')
http=legacy.http
SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
PRIOR=tuple(k for k in legacy.ACTIONS if k!='sources')
CASES=('rounding','calls','expert','sources','landing')
QUERIES=['本来该停','为什么方差会从','会不会丢两次','给校准程序做一次数值检查']


def run(work,cli,name):
    repo,mark,stage=site.locate(work)
    tip=mark['source']
    actual=stage/'pages'
    if name in PRIOR:
        # Only adapt how the old browser harness finds the site. It still runs the original probes.
        with patch.object(legacy.site,'locate',lambda path,finished=True: site.locate(path,finished)):
            legacy.runner(work,cli,name)
        return
    assert name in CASES
    folder=work/'output/playwright'/name
    folder.mkdir(parents=True,exist_ok=True)
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=folder.as_posix())
    def get(key):
        return json.loads(legacy.pick(repo,tip,HERE/(key+'.json')))
    if name=='rounding':
        script=HERE/'greedy-rounding-20261229-site.js'
        config['rows']=get('greedy-rounding-20261229')['rows']
    elif name=='calls':
        script=HERE/'decoder-calls-20261229-site.js'
        first,second=['zh-cn/course/'+path+'#'+tag for path,tag in site.ROUTES.items() if path.startswith('06-')]
        config.update(first=first,second=second)
    elif name=='expert':
        script=HERE/'mistral-five-20261229-site.js'
        config['rows']=get('mistral-five-20261229')['overlap']
    elif name=='sources':
        script=site.prior.sources.JS
        catalog=read(repo/site.earlier.CATALOG)
        config['probes']=[dict(slug=e['slug'],sources=[site.prior.normalized(x) for x in e['sources']])
                          for e in catalog if e['slug'] in site.ANCHORS]
        assert len(config['probes'])==7
    elif name=='landing':
        script=JS
        config['items']=[[path,tag,query] for (path,tag),query in zip(site.ROUTES.items(),QUERIES,strict=True)]
    text=script.read_text('utf8') if script==JS else legacy.pick(repo,tip,script)
    assert text.count('__CONFIG__')==1
    probe=work/('verify-'+name+'.js')
    probe.write_text(text.replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with http.serve(work,actual):
        visits=http.cli_run.exercise(str(cli),probe)
    assert not visits['errors'],visits['errors'][:3]
    if name=='rounding':
        rows=visits['checks']
        expected={(w,px,x['higher'],x['temperature'],x['bits'],*x['saved'],x['scoreID'],x['savedID'])
                  for w in (320,390,768,1280) for px in (17,22) for x in config['rows']}
        assert len(rows)==96 and len(visits['screens'])==8 and visits['visits']==[320,390,768,1280]
        assert {tuple(r[:9]) for r in rows if max(r[10:])<=1}==expected
        assert min(r[9] for r in rows if r[1]==22)>max(r[9] for r in rows if r[1]==17)
    elif name=='calls':
        assert len(visits['tests'])==16
        assert {(r['width'],r['px'],r['anchor']) for r in visits['tests']}=={
            (w,px,a) for w in [320,390,768,1280] for px in [17,22] for a in ['#variance-divisor','#count-dropout-calls']}
        assert all(max(r['status'][:2])<=1 and r['scroll'][1]+1>=r['scroll'][0] for r in visits['tests'])
    elif name=='expert':
        assert len(visits['short'])==4 and len(visits['cases'])==176
        assert len(visits['screens'])==8 and len(visits['links'])==16
        assert {tuple(row[:6]) for row in visits['cases']}=={
            (w,px,r['model'],r['overlap'],r['unique'],r['bytes']) for w in (320,390,768,1280)
            for px in (17,22) for r in config['rows']}
    elif name=='sources':
        assert len(visits['cases'])==14
        for row in visits['cases']:
            assert len(row['counts'])==(4 if row['entries']>8 else 0)
    elif name=='landing':
        assert len(visits['checks'])==len(visits['observed'])==8
        assert {(r['width'],r['tag']) for r in visits['checks']}=={
            (w,t) for w in [320,1280] for t in site.ROUTES.values()}
        print('landings',visits['checks'],flush=True)
    photos={photo:digest(folder/photo) for photo in visits.get('screens',[])}
    write(work/('browser-'+name+'.json'),dict(action=name,manifest=mark['manifest'],tip=tip,driver=digest(SELF),
          script=digest(script),visits=visits,screens=photos))
    print('browser',name,{k:len(v) for k,v in visits.items() if type(v)==list},flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    directory=site.driver.directory(sys.argv[1])
    cli=Path(sys.argv[2]).resolve(strict=True)
    for action in sys.argv[3:] or CASES+PRIOR:
        run(directory,cli,action)
