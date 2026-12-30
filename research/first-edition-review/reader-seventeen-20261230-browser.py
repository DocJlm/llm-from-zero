"""Check all courses against the complete reader build, plus search and return visits."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
import json
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

site=import_module('reader-seventeen-20261230-site')
prior=import_module('reader-update-20261229-browser')
http=prior.http
SELF=Path(__file__).resolve()
LEGACY=prior.CASES+prior.PRIOR
COURSES=tuple('part'+str(n) for n in range(1,9))
BATCHES=tuple('part'+n+letter for n in ('09','10') for letter in 'abcde')
RELEASE='labs/finetuning-experiments/finetuning-experiments.zip'
LANDINGS=('first-four','last-four','ninth-links','tenth-links')
LAB13=SELF.with_name('reader-eight-20261229-lab13.js')
LANDINGS=LANDINGS+('math-links','systems-links','application-links','project-links')
WALK=SELF.with_name('reader-seventeen-20261230-walk.js')
SWEEPS=tuple(f'courses-{width}-{i}' for width in (320,1280) for i in range(4))
ACTIONS=BATCHES+COURSES+LANDINGS+LEGACY+('lab13',)+SWEEPS
TAGS=['prefix-choice','script-or-cwd','match-by-id','transpose-trap','score-windows','trace-heads','sampled-minimum','target-ledger',
      'same-token-budget','second-block-probabilities','follow-attention-path','four-denoising-rounds',
      'sft-answers','nf4-payload','which-prefix','retention-counts']


TAGS+=['four-verifier-slots','one-shared-weight','child-errors','resume-rollout-budget',
       'tile-reads','rank-groups','pooled-waits','prefill-work',
       'pending-grade','card-token-offset','decimal-example','screen-and-messages',
       'speaker-evidence','flow-one-step','paragraph-coverage','claim-edits']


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


def batch(name,repo,tip,work,stage):
    stem=name+'-goals-20261229'
    def get(label):
        return json.loads(prior.legacy.pick(repo,tip,HERE/(stem+'-'+label+'.json')))
    evidence,lab=get('site'),get('labs')
    wanted={v[2] for v in evidence['visits']}
    slugs={p['order']:'zh-cn/'+p['slug'] for p in read(repo/'docs/.vitepress/theme/data/catalog.json')
           if p['kind']=='course' and p['order'] in wanted}
    assert wanted==set(slugs)
    packages={}
    downloads=site.driver.latest['update']['downloads']
    for _,_,path,size,checksum in evidence['links']:
        assert size==downloads[path]['download'] and checksum==downloads[path]['sha256']
        packages[path]=dict(path='docs/public/'+path,bytes=size,sha256=checksum)
    cases=dict(packages=packages,variants=lab['cases'],scores=lab.get('scores'))
    if name.startswith('part10'):
        assert RELEASE in packages
        entry,=[r for r in read(stage/'manifest.json')['release'] if r['path']==RELEASE]
        archive=stage/'release'/entry['name']
        assert archive.resolve(strict=True).parent==stage/'release'
        assert digest(archive)==packages[RELEASE]['sha256'] and archive.stat().st_size==packages[RELEASE]['bytes']
        assert entry['url']=='https://github.com/DocJlm/llm-from-zero/releases/download/'+site.driver.prev.PREVIEW+'/'+entry['name']
        cases['release']=dict(url=entry['url'],file=archive.as_posix(),path=RELEASE)
    return HERE/(stem+'-site.js'),dict(slugs=slugs,cases=cases),evidence


def release_fixture(program):
    # Verify the real rendered URL. Fulfil only that exact request with staged bytes, without leaving the machine.
    page='const p=await ctx.newPage()'
    old='const url=await el.evaluate(e=>e.href)'
    assert all(program.count(text)==1 for text in (page,old,'},url)'))
    return program.replace(page,page+"""
      await p.route(cases.release.url,route=>route.fulfill({path:cases.release.file,
        headers:{'Access-Control-Allow-Origin':'*'},contentType:'application/zip'}))""").replace(old,"""const href=await el.evaluate(e=>e.href)
          check(href===cases.release.url||href===base+'labs/shift-reload/shift-reload.zip',href)
          const url=href===cases.release.url?base+cases.release.path:href""").replace('},url)','},href)')


def anchors(name):
    at=4*LANDINGS.index(name)
    chosen=TAGS[at:at+4]
    if at<16:
        additions=import_module('reader-eight-20261229-site' if at<8 else 'reader-ten-20261229-site').additions()
    else:
        import re
        additions={}
        for item in read(ROOT/site.earlier.CATALOG):
            if item['kind']!='course' or item['order']<1101:continue
            slug=item['slug']
            text=(ROOT/'docs/zh-cn'/(slug+'.md')).read_text('utf8')
            additions[slug]={tag:title for title,tag in re.findall(r'^#{2,4} (.+?) \{#([-a-z0-9]+)\}',text,re.M)}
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
    if name in SWEEPS:
        _,width,index=name.split('-')
        revised=site.additions()
        rows=sorted([item['order'],item['slug'],list(revised.get(item['slug'],{}))]
                    for item in read(repo/site.earlier.CATALOG) if item['kind']=='course')
        assert len(rows)==180 and sum(len(r[2]) for r in rows)==45
        section=rows[int(index)*45:(int(index)+1)*45]
        src,options=WALK,dict(width=int(width),items=section)
    elif name in BATCHES:
        n=name[4:]
        src,options,previous=batch(name,repo,tip,work,stage)
    elif name in COURSES:
        n=int(name[-1])
        src,options,previous=inputs(n,repo,tip)
    elif name=='lab13':
        src,options=LAB13,{}
    else:
        src,options=prior.JS,dict(items=anchors(name))
    program=src.read_text('utf8') if name=='lab13' or name in SWEEPS else prior.legacy.pick(repo,tip,src)
    assert program.count('__CONFIG__')==1
    if name in BATCHES and RELEASE in options['cases']['packages']:
        program=release_fixture(program)
    # Separate preview processes can be used for old pages and new exercises.
    port=http.PORT+(7 if name in SWEEPS else 6 if name in LANDINGS else 1 if name in COURSES else 2)
    config=dict(**options,base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=folder.as_posix())
    js=folder/'run.js'
    js.write_text(program.replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with patch.object(http,'PORT',port),http.serve(folder,stage/'pages'):
        hits=http.cli_run.exercise(str(cli),js)
    assert not hits['errors'],hits['errors'][:3]
    if name in SWEEPS:
        visits=hits['visits']
        assert [r[0] for r in visits]==[r[0] for r in section]
        assert all(r[1]==int(width) and r[2]==(22 if int(width)==320 else 17) and max(r[3:5])<=1 for r in visits)
        summary=hits
    elif name in COURSES+BATCHES:
        summary=validate(n,hits,options,previous)
        if name in BATCHES:
            summary['stagedRelease']=sum(r[2]==RELEASE for r in hits['links'])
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
    print('browser',name,summary if name in COURSES+BATCHES else len(hits.get('visits',hits.get('checks',[]))),flush=True)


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
