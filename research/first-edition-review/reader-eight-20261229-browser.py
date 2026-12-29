"""Replay the eight course fixtures against the complete reader build, plus search and return visits."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import json
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

site=import_module('reader-eight-20261229-site')
prior=import_module('reader-update-20261229-browser')
http=prior.http
SELF=Path(__file__).resolve()
LEGACY=prior.CASES+prior.PRIOR
COURSES=tuple('part'+str(n) for n in range(1,9))
LANDINGS=('first-four','last-four')
LAB13=SELF.with_name('reader-eight-20261229-lab13.js')
ACTIONS=LEGACY+COURSES+LANDINGS+('lab13',)
TAGS=['prefix-choice','script-or-cwd','match-by-id','transpose-trap','score-windows','trace-heads','sampled-minimum','target-ledger']


def inputs(part,repo,tip):
    stem=f'part{part:02d}-goals-20261229'
    def evidence(name):
        return json.loads(prior.legacy.pick(repo,tip,HERE/(stem+'-'+name+'.json')))
    theme=repo/'docs/.vitepress/theme/data'
    slugs={p['order']:'zh-cn/'+p['slug'] for p in read(theme/'catalog.json')
           if p['kind']=='course' and p['order']//100==part}
    options=dict(slugs=slugs)
    if part==1:
        options['tokens']=read(theme/'token-examples.json')['examples']
    elif part==2:
        slugs[4]='zh-cn/labs/practice-audit'
    elif part==3:
        options['cases']=evidence('examples')['basic']['pairing']
    elif part==4:
        options['cases']=read(theme/'topic-storage.json')['trace']
    elif part==5:
        options['cases']=evidence('examples')['scoring']['scenarios']
    elif part==6:
        lab=evidence('labs')
        options['cases']={key:lab[key] for key in ('package','attention','layouts')}
    elif part==7:
        lab=evidence('labs')
        options['cases']=dict(package=lab['package'],choices=lab['choices'],points=read(theme/'first-evaluations.json'))
    elif part==8:
        lab=evidence('labs')
        packs={x['path'].removeprefix('docs/public/'):x for x in lab['archives']}
        options['cases']=dict(packages=packs,table=lab['table'],counts=lab['provenance']['counts'],scores=lab['cards']['scores'])
    return HERE/(stem+'-site.js'),options,evidence('site')


def anchors(name):
    chosen=TAGS[:4] if name==LANDINGS[0] else TAGS[4:]
    additions=site.additions()
    result=[]
    for tag in chosen:
        [(slug,title)]=[(slug,row[tag]) for slug,row in additions.items() if tag in row]
        assert slug.startswith('course/')
        result.append([slug[7:],tag,title])
    return result


def validate(n,visits,options,previous):
    assert not visits['errors']
    rows=visits['visits']
    if n==1:
        normalized=[[w,px,k,d] for w,k,px,d in rows]
    else:
        normalized=rows
    expected={(w,px,k) for w in [320,1280] for px in [17,22] for k in options['slugs']}
    assert len(normalized)==len(expected)
    assert {(w,px,k) for w,px,k,d in normalized if d<=1}==expected
    if n==1:
        states=visits['checks']
        assert [r[:4] for r in states]==[r[:4] for r in previous['cases']]
        assert all(d<=1 and size>=44 for *_,d,size in states)
    else:
        states=visits['states']
        assert states==previous['states'],(n,'states')
        assert visits['links']==previous['links'],(n,'links')
        if 'images' in previous:
            assert visits['images']==previous['images']
    return dict(pages=len(options['slugs']),views=len(rows),states=len(states),links=len(visits.get('links',[])),
                worstOverflow=max(row[-1] for row in rows),matchedFixture=True,
                checks=sha256(json.dumps(visits,ensure_ascii=False,sort_keys=True).encode()).hexdigest())


def run(work,cli,name):
    assert name in ACTIONS
    repo,mark,stage=site.locate(work)
    tip=mark['source']
    result=work/('browser-'+name+'.json')
    if result.exists():
        data=read(result)
        assert data['manifest']==mark['manifest'] and data['tip']==tip and data['action']==name
        assert data['driver']==expected_driver(name)
        print('already verified',name,flush=True)
        return
    print('browser start',name,flush=True)
    if name in LEGACY:
        with patch.object(prior,'site',site):
            prior.run(work,cli,name)
        return
    folder=work/'output/playwright'/name
    folder.mkdir(parents=True,exist_ok=True)
    if name in COURSES:
        n=int(name[-1])
        src,options,previous=inputs(n,repo,tip)
    elif name=='lab13':
        src,options=LAB13,{}
    else:
        src,options=prior.JS,dict(items=anchors(name))
    program=src.read_text('utf8') if name=='lab13' else prior.legacy.pick(repo,tip,src)
    assert program.count('__CONFIG__')==1
    # Separate preview processes can be used for old pages and new exercises.
    port=http.PORT+(1 if name in COURSES else 2)
    config=dict(**options,base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=folder.as_posix())
    js=folder/'run.js'
    js.write_text(program.replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with patch.object(http,'PORT',port),http.serve(folder,stage/'pages'):
        hits=http.cli_run.exercise(str(cli),js)
    assert not hits['errors'],hits['errors'][:3]
    if name in COURSES:
        summary=validate(n,hits,options,previous)
    elif name=='lab13':
        assert [r['width'] for r in hits['checks']]==[320,1280] and len(hits['screens'])==2
        summary=hits
    else:
        print('search return checks',hits['checks'],flush=True)
        assert len(hits['checks'])==len(hits['observed'])==8
        assert {(r['width'],r['tag']) for r in hits['checks'] if r['removed'] and r['history']
                and r['offset']<5 and r['named']}=={(w,tag) for w in [320,1280] for _,tag,_ in options['items']}
        for row in hits['observed']:
            assert row['query'] in row['title'] and row['query'] in row['label']
            assert abs(row['restored']-row['y'])<5
        summary=hits
    photos={p.name:digest(p) for p in folder.glob('*.png')}
    write(result,dict(action=name,manifest=mark['manifest'],tip=tip,driver=digest(SELF),
          script=digest(src),visits=summary,screens=photos))
    print('browser',name,summary if name in COURSES else len(hits['checks']),flush=True)


def expected_driver(name):
    if name in prior.CASES:
        return digest(prior.SELF)
    if name in prior.PRIOR:
        return digest(prior.legacy.SELF)
    return digest(SELF)


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    directory=site.driver.directory(sys.argv[1])
    cli=Path(sys.argv[2]).resolve(strict=True)
    for action in sys.argv[3:] or ACTIONS:
        run(directory,cli,action)
