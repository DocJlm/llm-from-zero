"""Run the archived browser cases and the two latest probes on the production build."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
site=import_module('reader-delivery-20261230-site')
before=import_module('reader-integrated-20261230-browser')
http=before.http
extra=('versions','rankings')


def exercise(work,cli,name):
    repo,mark,stage=site.locate(work)
    root=stage/'pages'
    folder=work/'output/playwright'/name
    folder.mkdir(parents=True,exist_ok=True)
    assert folder.resolve(strict=True)==folder
    port=http.PORT+(19 if name=='versions' else 20)
    url=f'http://127.0.0.1:{port}/llm-from-zero/'
    config=dict(base=url,folder=folder.as_posix())
    records={}
    def load(path):
        raw=site.git(repo,'show',mark['source']+':'+path)
        assert raw==site.git(ROOT,'show',mark['private']+':'+path)
        records[path]=sha256(raw).hexdigest()
        return json.loads(raw)
    expected={}
    if name=='versions':
        script=HERE/'browser-notices-20261230-site.js'
        versions=load('docs/.vitepress/application-versions.json')
        sources=load('research/first-edition-review/browser-notices-20261230.json')['sources'][:3]
        notice='notices/browser-MIT.txt'
        assert digest(root/notice)==digest(repo/'docs/public'/notice)
        expected['browser-MIT.txt']=digest(root/notice)
        config['items']=[]
        for row,app,slug in zip(versions[1:],('study','evidence'),(
                'course/15-applications/delivering-a-debuggable-assistant','labs/multimodal-evidence-assistant'),strict=True):
            path=row['path']
            change=read(work/'update.json')['packages'][path]
            assert row['current']==change['current']==digest(root/path)
            hashes=[m['sha256'] for r in sources if r['package']==path and r['sha256']==row['previous']
                    for m in r['installers']]
            assert len(hashes)==2
            key=Path(path).name
            expected[key]=row['current']
            config['items'].append(dict(**row,app=app,name=key,slug='zh-cn/'+slug,hashes=hashes))
    else:
        assert name=='rankings'
        script=HERE/'batch-perplexity-20261230.js'
        tests=load('research/reading/scaling-batch-20261230.json')
        routes=['zh-cn/'+k for k in site.ANCHORS if k not in site.old.ANCHORS]
        assert len(routes)==3
        config.update(routes=routes,samples=tests['bySize'])
    raw=before.suite.prior.legacy.pick(repo,mark['source'],script)
    assert raw.count('__CONFIG__')==1
    active=folder/'run.js'
    active.write_text(raw.replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with patch.object(http,'PORT',port),http.serve(folder,root):
        hits=http.cli_run.exercise(str(cli),active)
    assert not hits['errors'],hits['errors'][:3]
    photos={p.name:digest(p) for p in folder.glob('*.png')}
    entries={}
    if name=='versions':
        assert len(hits['events'])==20 and len(hits['downloads'])==16 and len(hits['views'])==26
        for w,tag,key,path in hits['downloads']:
            assert path==f'{w}-{tag}-{key}' and path not in entries and Path(path).name==path
            assert digest(folder/path)==expected[key]
            entries[path]=expected[key]
        assert {w for w,*_ in hits['events']}=={320,1280}
        for width in (320,1280):
            assert sum(w==width and show for w,_,_,show in hits['events'])==6
            assert sum(w==width and k=='browser-MIT.txt' for w,_,k,_ in hits['downloads'])==6
        assert len(photos)==4
    else:
        assert len(hits['checks'])==4 and all(q['states']==390 and q['swaps']==3 and q['overflow']<=1 for q in hits['checks'])
        assert {(r['width'],r['font']) for r in hits['checks']}=={(w,z) for w in (320,1280) for z in (17,22)}
        assert len(photos)==8
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/('additional-'+name+'.json'),dict(**mark,driver=digest(SELF),script=digest(script),
          screens=photos,action=name,visits=hits,verified=entries,inputs=records))
    print('confirmed',name,len(photos),len(entries),flush=True)


def run(work,cli,commands):
    for command in commands:
        if command in extra:
            exercise(work,cli,command)
        elif command in ('policies','sizes'):
            check=import_module('reader-integrated-20261230-'+command)
            with patch.object(check,'site',site):
                if command=='sizes':check.sample(work,cli)
                else:check.validate(work)
        else:
            with patch.object(before,'site',site):
                before.batch(work,cli,[command])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    view,_=site.build.change.base.reopen(sys.argv[1])
    assert len(set(before.ACTIONS))==sum(map(len,before.GROUPS.values()))==52
    run(view.parent,Path(sys.argv[2]).resolve(strict=True),sys.argv[3:])
