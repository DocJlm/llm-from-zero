"""Replay the same article and library tests with only the reading line changed."""
from importlib import import_module
from pathlib import Path
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,read,write,digest

SELF=Path(__file__).resolve()
base=import_module('visual-scoring-site-20261228')
PIN='d8f3ee9db6accf309bd1b4663452443366218a84'
PREVIOUS=base.SELF.with_suffix('.json')
previous=read(PREVIOUS)
assert previous['program']==digest(base.SELF) and not previous['correctLabelAtLanding']
assert not previous['build']['uploaded'] and previous['build']['source']==base.PIN
assert previous['browser']['browser']==digest(base.JS)
assert previous['library']['script']==digest(HERE/(base.SELF.stem+'-landing.js'))
FILES=['docs/.vitepress/theme/components/ReadingProgress.vue',
       'docs/.vitepress/theme/utils/readingPosition.js','tests/reading-position.test.mjs']


def locate(work):
    record=read(work/'build.json')
    site,=work.glob('pages-*')
    assert record['source']==PIN and not record['uploaded'] and not read(site/'manifest.json')['uploaded']
    assert record['driver']==previous['build']['driver']==digest(base.temporary.SELF)
    assert record['manifest']==digest(site/'manifest.json')
    assert record['tests']==851 and record['publishing']==28 and record['assets']==29
    return record,site


def finish(work):
    build,site=locate(work)
    changes=subprocess.check_output(['git','diff','--name-only',previous['build']['source'],PIN,'--',
                                    'docs','tests','scripts','publishing'],cwd=ROOT).decode().splitlines()
    assert sorted(changes)==sorted(FILES)
    result=dict(build=build,program=digest(SELF),replay=digest(base.SELF),
                old=digest(PREVIOUS),changed={p:digest(ROOT/p) for p in changes},uploaded=False)
    for name in ('page','browser','search','reading','library'):
        row=read(work/('visual-'+name+'.json'))
        assert row['manifest']==build['manifest']
        result[name]=row
    assert result['page']['links']==previous['page']['links']
    assert result['page']['panels']==previous['page']['panels']
    assert result['page']['packages']==previous['page']['packages']
    assert result['page']['modules']==previous['page']['modules']
    for slug,entry in result['page']['files'].items():
        assert entry['source']==previous['page']['files'][slug]['source']==digest(ROOT/('docs/zh-cn/'+slug+'.md'))
        assert entry['html']==digest(site/('pages/zh-cn/'+slug+'.html'))
    for task,meta in build['logs'].items():
        assert meta['exit']==0 and digest(work/(task+'.log'))==meta['log']
    assert result['search']['semantic']['received']['canonical']==previous['search']['semantic']['received']['canonical']
    for name,sha in result['search']['scripts'].items():
        assert sha==digest(HERE/(name+'.mjs'))==previous['search']['scripts'][name]
    for name in ('rows','priorFirst','oldDigest','replayed'):
        assert result['search']['more'][name]==previous['search']['more'][name]
    assert result['browser']['browser']==digest(base.JS)
    for name in ('moves','points','links','meter','regions','history','slider','shapes'):
        assert result['browser']['visits'][name]==previous['browser']['visits'][name],name
    assert not result['browser']['visits']['errors'] and not result['reading']['answers']['errors']
    for image in result['browser']['visits']['pictures']+result['reading']['answers']['pictures']:
        assert image['sha256']==digest(work/image['file'])
    assert result['library']['script']==previous['library']['script']
    observed=result['library']['result']['controls']
    assert [r['width'] for r in observed]==[320,1280]
    for row,old in zip(observed,previous['library']['result']['controls'],strict=True):
        assert '0.16' in row['atLink'] and '0.16' not in old['atLink'] and '0.16' in row['caption']
        assert row['query']==old['query'] and abs(row['heading']-row['returned'])<5
        assert abs(row['initial']-row['restored'])<7 and row['removed']
    result['correctLabelAtLanding']=True
    base.temporary.confirm(PIN)
    write(work/'checked.json',result)
    (work/'checked.json').replace(work/'verified.json')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    base.locate=locate
    {'page':base.page,'search':base.search,'browser':base.browser,'library':base.library,
     'reading':base.reading,'finish':finish}[sys.argv[1]](*(Path(x).resolve(strict=True) for x in sys.argv[2:]))
