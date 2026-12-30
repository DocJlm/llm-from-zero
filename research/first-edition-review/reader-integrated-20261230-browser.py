"""Re-exercise the full staged site with the previous browser fixtures, plus the changed pages."""
from contextlib import contextmanager
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

site=import_module('reader-integrated-20261230-site')
suite=import_module('reader-seventeen-20261230-browser')
routes=import_module('reader-seventeen-20261230-routes')
downloads=import_module('reader-seventeen-20261230-downloads')
http=suite.http
SELF=Path(__file__).resolve()
MORE=('epsilon','revised-sources','new-landing')
GROUPS=dict(walk=suite.SWEEPS,core=suite.COURSES+suite.BATCHES,links=suite.LANDINGS,
            features=suite.LEGACY+('lab13',),changes=MORE)
ACTIONS=(*suite.ACTIONS,*MORE)
LESSON='course/04-neural-networks/optimizers-and-learning-rate'


@contextmanager
def bind(work):
    # Each legacy probe retains its own exact questions, anchors, test inputs and expected results.
    repo,mark,stage=site.locate(work)
    source=mark['source']
    def locate(path,finished=False):
        assert path==work and digest(stage/'manifest.json')==mark['manifest']
        assert site.git(repo,'rev-parse','HEAD').decode().strip()==source
        return site.locate(path,True) if finished else (repo,mark,stage)
    with patch.object(suite.site,'locate',locate):
        yield repo,mark,stage


def exercise(work,cli,name,repo,mark,stage):
    output=work/('browser-'+name+'.json')
    if output.exists():
        data=read(output)
        assert data['manifest']==mark['manifest'] and data['tip']==mark['source'] and data['driver']==digest(SELF)
        return
    folder=work/'output/playwright'/name
    folder.mkdir(parents=True,exist_ok=True)
    port=http.PORT+9
    url=f'http://127.0.0.1:{port}/llm-from-zero/'
    config=dict(folder=folder.as_posix(),base=url)
    if name=='epsilon':
        script=HERE/'adam-epsilon-20261230-site.js'
        config.update(lesson='zh-cn/'+LESSON,cases=read(repo/HERE.relative_to(ROOT)/'adam-epsilon-20261230.json')['rows'])
    elif name=='new-landing':
        script=suite.prior.JS
        config['items']=[[LESSON.removeprefix('course/'),'adam-epsilon','第一步为什么差了五倍多']]
    else:
        assert name=='revised-sources'
        script=site.prior.sources.JS
        choices={LESSON,'course/12-training-systems/training-profiling','labs/failure-evidence'}
        config['probes']=[dict(slug=row['slug'],sources=[site.prior.normalized(t) for t in row['sources']])
                          for row in read(repo/site.earlier.CATALOG) if row['slug'] in choices]
        assert len(config['probes'])==3
    raw=suite.prior.legacy.pick(repo,mark['source'],script)
    assert raw.count('__CONFIG__')==1
    program=folder/'run.js'
    program.write_text(raw.replace('__CONFIG__',json.dumps(config,ensure_ascii=False)),encoding='utf8')
    with patch.object(http,'PORT',port),http.serve(folder,stage/'pages'):
        hits=http.cli_run.exercise(str(cli),program)
    assert not hits['errors'],hits['errors'][:2]
    if name=='epsilon':
        rows=hits['runs']
        assert len(rows)==4 and {(r['width'],r['font']) for r in rows}=={(w,n) for w in (320,1280) for n in (17,22)}
        for row in rows:
            assert row['states']==54 and max(row['overflow'],row['status']['overflow'])<=1
            assert row['status']['font']==str(row['font'])+'px'
            assert row['status']['formulas']==121 and not row['status']['errors']
            assert (folder/row['image']).is_file()
    elif name=='new-landing':
        assert {r['width'] for r in hits['checks']}=={320,1280}
        assert all(r['link'] and r['removed'] and r['history'] and r['named'] and r['offset']<5 for r in hits['checks'])
    else:
        assert len(hits['cases'])==6
        assert sum(bool(r['counts']) for r in hits['cases'])==2
    photos={p.name:digest(p) for p in folder.glob('*.png')}
    write(output,dict(action=name,manifest=mark['manifest'],tip=mark['source'],driver=digest(SELF),
                     script=digest(script),visits=hits,screens=photos))
    print('verified',name,flush=True)


def batch(work,cli,commands):
    with bind(work) as (repo,mark,stage):
        for command in commands:
            if command=='routes':
                with patch.object(routes,'site',site):
                    routes.run(work)
            elif command=='downloads':
                # The three packages have the same content and release split as the previous test.
                archive=site.build.change.run.edition['update']['downloads']
                before=read(work/'update.json')
                def with_archives(path):
                    data=read(path)
                    if path==work/'update.json':
                        assert data==before
                        return dict(data,downloads=archive)
                    return data
                with patch.object(downloads,'site',site),patch.object(downloads,'read',with_archives):
                    downloads.run(work,cli)
            else:
                for name in GROUPS.get(command,(command,)):
                    assert name in ACTIONS
                    if name in MORE:
                        exercise(work,cli,name,repo,mark,stage)
                    else:
                        suite.run(work,cli,name)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert len(set(ACTIONS))==sum(map(len,GROUPS.values()))==52
    assert set(ACTIONS)==set().union(*GROUPS.values())
    view,_=site.build.change.base.reopen(sys.argv[1])
    batch(view.parent,Path(sys.argv[2]).resolve(strict=True),sys.argv[3:] or list(GROUPS))
